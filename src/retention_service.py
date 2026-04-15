from __future__ import annotations

from typing import Dict, List, Optional

from src.db import neo4j_client


ALLOWED_LABELS = {
    "Episode",
    "Event",
    "Session",
    "Reflection",
    "Summary",
    "PromotionCandidate",
    "ReviewItem",
}


def resolve_retention_policies(namespace: str, project_id: Optional[str] = None) -> List[Dict[str, object]]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (p:RetentionPolicy)
        WHERE p.namespace IN ["global", $namespace]
          AND (
            $project_id IS NULL
            OR p.project_id IS NULL
            OR p.project_id = "global"
            OR p.project_id = $project_id
          )
        RETURN p.namespace AS namespace,
               p.id AS id,
               p.project_id AS project_id,
               p.target_label AS target_label,
               p.max_age_days AS max_age_days,
               p.action AS action
        ORDER BY
          CASE WHEN p.namespace = $namespace THEN 0 ELSE 1 END,
          CASE WHEN p.project_id = $project_id THEN 0 WHEN p.project_id = "global" THEN 1 ELSE 2 END
        """,
        namespace=namespace,
        project_id=project_id,
    )

    chosen: Dict[str, Dict[str, object]] = {}
    for row in records:
        label = row["target_label"]
        if label not in chosen:
            chosen[label] = dict(row)

    return list(chosen.values())


def upsert_retention_exception(namespace: str, node_id: str, reason: str, project_id: Optional[str] = None) -> dict:
    exception_id = f"ret_ex_{node_id}"

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n {namespace: $namespace, id: $node_id})
        MERGE (e:RetentionException {namespace: $namespace, id: $exception_id})
        SET e.node_id = $node_id,
            e.reason = $reason,
            e.project_id = coalesce($project_id, n.project_id, "global"),
            e.created_at = datetime()

        MERGE (e)-[:EXEMPTS]->(n)
        SET n.retention_exempt = true

        RETURN e.id AS id, n.id AS node_id, n.retention_exempt AS retention_exempt
        """,
        namespace=namespace,
        node_id=node_id,
        exception_id=exception_id,
        reason=reason,
        project_id=project_id,
    )
    if not records:
        raise ValueError(f"Node not found for retention exemption: {namespace}/{node_id}")
    return dict(records[0])


def list_retention_exceptions(namespace: str) -> list[dict]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (e:RetentionException {namespace: $namespace})-[:EXEMPTS]->(n)
        RETURN e.id AS id,
               e.node_id AS node_id,
               e.reason AS reason,
               e.project_id AS project_id
        ORDER BY e.created_at DESC
        """,
        namespace=namespace,
    )
    return [dict(r) for r in records]


def _count_retention_candidates(
    namespace: str,
    label: str,
    project_id: Optional[str],
    max_age_days: int,
) -> int:
    status_filter = ""
    if label == "PromotionCandidate":
        status_filter = 'AND n.status IN ["applied", "review_rejected"]'
    elif label == "ReviewItem":
        status_filter = 'AND n.status IN ["approved", "rejected"]'

    query = f"""
    MATCH (n:{label})
    WHERE n.namespace = $namespace
      AND (
        $project_id IS NULL
        OR n.project_id IS NULL
        OR n.project_id = "global"
        OR n.project_id = $project_id
      )
      AND coalesce(n.archived, false) = false
      AND coalesce(n.retention_exempt, false) = false
      AND coalesce(n.timestamp, n.created_at, n.applied_at, n.decided_at) < datetime() - duration({{days: $max_age_days}})
      {status_filter}
    RETURN count(n) AS count
    """
    records, _, _ = neo4j_client.execute_query(
        query,
        namespace=namespace,
        project_id=project_id,
        max_age_days=max_age_days,
    )
    return int(records[0]["count"]) if records else 0


def _apply_retention_rule(
    namespace: str,
    label: str,
    project_id: Optional[str],
    max_age_days: int,
    action: str,
) -> int:
    status_filter = ""
    if label == "PromotionCandidate":
        status_filter = 'AND n.status IN ["applied", "review_rejected"]'
    elif label == "ReviewItem":
        status_filter = 'AND n.status IN ["approved", "rejected"]'

    if action == "archive":
        query = f"""
        MATCH (n:{label})
        WHERE n.namespace = $namespace
          AND (
            $project_id IS NULL
            OR n.project_id IS NULL
            OR n.project_id = "global"
            OR n.project_id = $project_id
          )
          AND coalesce(n.archived, false) = false
          AND coalesce(n.retention_exempt, false) = false
          AND coalesce(n.timestamp, n.created_at, n.applied_at, n.decided_at) < datetime() - duration({{days: $max_age_days}})
          {status_filter}
        SET n.archived = true,
            n.archived_at = datetime(),
            n.archived_reason = $archived_reason
        RETURN count(n) AS count
        """
        records, _, _ = neo4j_client.execute_query(
            query,
            namespace=namespace,
            project_id=project_id,
            max_age_days=max_age_days,
            archived_reason=f"retention_{label.lower()}",
        )
        return int(records[0]["count"]) if records else 0

    if action == "delete":
        query = f"""
        MATCH (n:{label})
        WHERE n.namespace = $namespace
          AND (
            $project_id IS NULL
            OR n.project_id IS NULL
            OR n.project_id = "global"
            OR n.project_id = $project_id
          )
          AND coalesce(n.retention_exempt, false) = false
          AND coalesce(n.timestamp, n.created_at, n.applied_at, n.decided_at) < datetime() - duration({{days: $max_age_days}})
          {status_filter}
        WITH collect(n) AS doomed, count(n) AS count
        FOREACH (x IN doomed | DETACH DELETE x)
        RETURN count
        """
        records, _, _ = neo4j_client.execute_query(
            query,
            namespace=namespace,
            project_id=project_id,
            max_age_days=max_age_days,
        )
        return int(records[0]["count"]) if records else 0

    return 0


def apply_retention(
    namespace: str,
    project_id: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, object]:
    policies = resolve_retention_policies(namespace=namespace, project_id=project_id)

    summary: List[Dict[str, object]] = []
    total_count = 0

    for policy in policies:
        label = str(policy["target_label"])
        max_age_days = int(policy["max_age_days"])
        action = str(policy["action"])

        if label not in ALLOWED_LABELS:
            continue

        if dry_run:
            count = _count_retention_candidates(
                namespace=namespace,
                label=label,
                project_id=project_id,
                max_age_days=max_age_days,
            )
        else:
            count = _apply_retention_rule(
                namespace=namespace,
                label=label,
                project_id=project_id,
                max_age_days=max_age_days,
                action=action,
            )

        total_count += count
        summary.append(
            {
                "label": label,
                "action": action,
                "max_age_days": max_age_days,
                "count": count,
            }
        )

    return {
        "namespace": namespace,
        "project_id": project_id,
        "dry_run": dry_run,
        "total_count": total_count,
        "rules": summary,
    }

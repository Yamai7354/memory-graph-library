from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional

from src.db import neo4j_client
from src.metrics_service import snapshot_namespace_health


def _slug(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


DEFAULT_ALERT_POLICY = {
    "dedupe_window_minutes": 60,
    "escalate_after_hours": 24,
    "escalate_severity": "critical",
}


def upsert_alert_policy(
    namespace: str,
    policy_id: str,
    project_id: Optional[str],
    alert_type: str,
    name: str,
    dedupe_window_minutes: int,
    escalate_after_hours: int,
    escalate_severity: str,
) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MERGE (p:AlertPolicy {namespace: $namespace, id: $policy_id})
        SET p.project_id = coalesce($project_id, "global"),
            p.alert_type = $alert_type,
            p.name = $name,
            p.dedupe_window_minutes = $dedupe_window_minutes,
            p.escalate_after_hours = $escalate_after_hours,
            p.escalate_severity = $escalate_severity
        RETURN p.id AS id, p.alert_type AS alert_type, p.name AS name
        """,
        namespace=namespace,
        policy_id=policy_id,
        project_id=project_id,
        alert_type=alert_type,
        name=name,
        dedupe_window_minutes=dedupe_window_minutes,
        escalate_after_hours=escalate_after_hours,
        escalate_severity=escalate_severity,
    )
    return dict(records[0])


def list_alert_policies(namespace: Optional[str] = None) -> List[Dict[str, Any]]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (p:AlertPolicy)
        WHERE $namespace IS NULL OR p.namespace = $namespace
        RETURN p.namespace AS namespace,
               p.id AS id,
               p.project_id AS project_id,
               p.alert_type AS alert_type,
               p.name AS name,
               p.dedupe_window_minutes AS dedupe_window_minutes,
               p.escalate_after_hours AS escalate_after_hours,
               p.escalate_severity AS escalate_severity
        ORDER BY p.namespace, p.id
        """,
        namespace=namespace,
    )
    return [dict(r) for r in records]


def resolve_alert_policy(namespace: str, alert_type: str, project_id: Optional[str] = None) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (p:AlertPolicy)
        WHERE p.alert_type = $alert_type
          AND p.namespace IN ["global", $namespace]
          AND (
            $project_id IS NULL
            OR p.project_id IS NULL
            OR p.project_id = "global"
            OR p.project_id = $project_id
          )
        RETURN p
        ORDER BY
          CASE WHEN p.namespace = $namespace THEN 0 ELSE 1 END,
          CASE WHEN p.project_id = $project_id THEN 0 WHEN p.project_id = "global" THEN 1 ELSE 2 END
        LIMIT 1
        """,
        namespace=namespace,
        alert_type=alert_type,
        project_id=project_id,
    )
    if records:
        return dict(records[0]["p"])
    return DEFAULT_ALERT_POLICY.copy()


def create_alert(
    namespace: str,
    project_id: str,
    alert_type: str,
    severity: str,
    title: str,
    detail: str,
    fingerprint: str,
) -> Dict[str, Any]:
    policy = resolve_alert_policy(namespace=namespace, alert_type=alert_type, project_id=project_id)
    dedupe_window_minutes = int(policy.get("dedupe_window_minutes", 60))

    existing, _, _ = neo4j_client.execute_query(
        """
        MATCH (a:AlertEvent {namespace: $namespace, fingerprint: $fingerprint})
        WHERE a.created_at >= datetime() - duration({minutes: $dedupe_window_minutes})
          AND a.status IN ["open", "acknowledged"]
        RETURN a.id AS id
        LIMIT 1
        """,
        namespace=namespace,
        fingerprint=fingerprint,
        dedupe_window_minutes=dedupe_window_minutes,
    )

    if existing:
        return {"alert_id": existing[0]["id"], "deduped": True}

    alert_id = f"alert_{_slug(fingerprint)}"

    neo4j_client.execute_query(
        """
        MERGE (a:AlertEvent {namespace: $namespace, id: $alert_id})
        SET a.project_id = $project_id,
            a.alert_type = $alert_type,
            a.severity = $severity,
            a.title = $title,
            a.detail = $detail,
            a.status = "open",
            a.fingerprint = $fingerprint,
            a.created_at = datetime()
        """,
        namespace=namespace,
        alert_id=alert_id,
        project_id=project_id,
        alert_type=alert_type,
        severity=severity,
        title=title,
        detail=detail,
        fingerprint=fingerprint,
    )
    return {"alert_id": alert_id, "deduped": False}


def list_alerts(namespace: str, status: Optional[str] = "open") -> List[Dict[str, Any]]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (a:AlertEvent {namespace: $namespace})
        WHERE $status IS NULL OR a.status = $status
        RETURN a.id AS id,
               a.project_id AS project_id,
               a.alert_type AS alert_type,
               a.severity AS severity,
               a.title AS title,
               a.detail AS detail,
               a.status AS status,
               a.created_at AS created_at,
               a.escalated_at AS escalated_at
        ORDER BY a.created_at DESC
        """,
        namespace=namespace,
        status=status,
    )
    return [dict(r) for r in records]


def acknowledge_alert(namespace: str, alert_id: str, acknowledged_by: str, notes: str | None = None) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (a:AlertEvent {namespace: $namespace, id: $alert_id})
        SET a.status = "acknowledged",
            a.acknowledged_by = $acknowledged_by,
            a.acknowledged_at = datetime(),
            a.notes = $notes
        RETURN a.id AS id, a.status AS status
        """,
        namespace=namespace,
        alert_id=alert_id,
        acknowledged_by=acknowledged_by,
        notes=notes,
    )
    if not records:
        raise ValueError(f"Alert not found: {namespace}/{alert_id}")
    return dict(records[0])


def escalate_open_alerts(namespace: str, project_id: Optional[str] = None) -> Dict[str, Any]:
    alerts, _, _ = neo4j_client.execute_query(
        """
        MATCH (a:AlertEvent {namespace: $namespace})
        WHERE a.status = "open"
          AND (
            $project_id IS NULL
            OR a.project_id IS NULL
            OR a.project_id = "global"
            OR a.project_id = $project_id
          )
        RETURN a.id AS id, a.project_id AS project_id, a.alert_type AS alert_type, a.created_at AS created_at
        """,
        namespace=namespace,
        project_id=project_id,
    )

    escalated = 0

    for row in alerts:
        pid = row["project_id"] or "global"
        policy = resolve_alert_policy(namespace=namespace, alert_type=row["alert_type"], project_id=pid)
        threshold = int(policy.get("escalate_after_hours", 24))
        severity = str(policy.get("escalate_severity", "critical"))

        records, _, _ = neo4j_client.execute_query(
            """
            MATCH (a:AlertEvent {namespace: $namespace, id: $alert_id})
            WHERE a.created_at < datetime() - duration({hours: $threshold_hours})
            SET a.severity = $severity,
                a.escalated_at = datetime()
            RETURN count(a) AS count
            """,
            namespace=namespace,
            alert_id=row["id"],
            threshold_hours=threshold,
            severity=severity,
        )

        escalated += int(records[0]["count"]) if records else 0

    return {"namespace": namespace, "project_id": project_id, "escalated_count": escalated}


def create_review_sla_alerts(namespace: str, project_id: Optional[str] = None, sla_hours: int = 24) -> Dict[str, object]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        WHERE r.status = "pending"
          AND (
            $project_id IS NULL
            OR r.project_id IS NULL
            OR r.project_id = "global"
            OR r.project_id = $project_id
          )
          AND r.created_at < datetime() - duration({hours: $sla_hours})
        RETURN r.id AS id,
               r.project_id AS project_id
        ORDER BY r.created_at ASC
        """,
        namespace=namespace,
        project_id=project_id,
        sla_hours=sla_hours,
    )

    created = 0
    for row in records:
        pid = row["project_id"] or "global"
        result = create_alert(
            namespace=namespace,
            project_id=pid,
            alert_type="review_sla",
            severity="warning",
            title="Review item exceeded SLA",
            detail=f"Review item {row['id']} has been pending longer than {sla_hours} hours.",
            fingerprint=f"review_sla|{namespace}|{row['id']}",
        )
        if not result["deduped"]:
            created += 1

    return {
        "namespace": namespace,
        "project_id": project_id,
        "sla_hours": sla_hours,
        "alerts_created": created,
    }


def create_namespace_drift_alerts(
    namespace: str,
    project_id: Optional[str] = None,
    node_growth_threshold: float = 0.35,
    pending_review_growth_threshold: int = 5,
    duplicate_growth_threshold: int = 2,
) -> Dict[str, object]:
    snapshot_namespace_health(namespace=namespace)

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:NamespaceHealthReport {namespace: $namespace})
        RETURN r.id AS id,
               r.node_count AS node_count,
               r.pending_review_count AS pending_review_count,
               r.duplicate_group_count AS duplicate_group_count,
               r.created_at AS created_at
        ORDER BY r.created_at DESC
        LIMIT 2
        """,
        namespace=namespace,
    )

    if len(records) < 2:
        return {
            "namespace": namespace,
            "alerts_created": 0,
            "reason": "not_enough_snapshots"
        }

    current = records[0]
    previous = records[1]
    created = 0
    pid = project_id or "global"

    previous_nodes = max(int(previous["node_count"] or 0), 1)
    node_growth = (int(current["node_count"] or 0) - int(previous["node_count"] or 0)) / previous_nodes
    duplicate_growth = int(current["duplicate_group_count"] or 0) - int(previous["duplicate_group_count"] or 0)
    review_growth = int(current["pending_review_count"] or 0) - int(previous["pending_review_count"] or 0)

    if node_growth >= node_growth_threshold:
        result = create_alert(
            namespace=namespace,
            project_id=pid,
            alert_type="namespace_drift",
            severity="warning",
            title="Namespace node growth spike",
            detail=f"Node growth ratio is {node_growth:.2f}, above threshold {node_growth_threshold:.2f}.",
            fingerprint=f"drift_nodes|{namespace}|{current['id']}",
        )
        if not result["deduped"]:
            created += 1

    if duplicate_growth >= duplicate_growth_threshold:
        result = create_alert(
            namespace=namespace,
            project_id=pid,
            alert_type="namespace_drift",
            severity="warning",
            title="Duplicate group growth spike",
            detail=f"Duplicate groups increased by {duplicate_growth}.",
            fingerprint=f"drift_duplicates|{namespace}|{current['id']}",
        )
        if not result["deduped"]:
            created += 1

    if review_growth >= pending_review_growth_threshold:
        result = create_alert(
            namespace=namespace,
            project_id=pid,
            alert_type="namespace_drift",
            severity="warning",
            title="Pending review growth spike",
            detail=f"Pending review items increased by {review_growth}.",
            fingerprint=f"drift_reviews|{namespace}|{current['id']}",
        )
        if not result["deduped"]:
            created += 1

    return {
        "namespace": namespace,
        "alerts_created": created,
        "node_growth": node_growth,
        "duplicate_growth": duplicate_growth,
        "review_growth": review_growth,
    }

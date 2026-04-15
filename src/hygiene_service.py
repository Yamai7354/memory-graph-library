from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

from src.db import neo4j_client
from src.metrics_service import snapshot_namespace_health
from src.retention_service import apply_retention


DUPLICATE_LABELS = ["Fact", "Rule", "Insight", "Preference", "MemoryBlock"]


def _slug(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _normalize_text(text: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9\s]+", " ", text.lower())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def _create_hygiene_run(namespace: str, project_id: Optional[str]) -> str:
    run_id = f"hygiene_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    neo4j_client.execute_query(
        """
        MERGE (r:HygieneRun {namespace: $namespace, id: $run_id})
        SET r.project_id = coalesce($project_id, "global"),
            r.status = "running",
            r.created_at = datetime($created_at)
        """,
        namespace=namespace,
        run_id=run_id,
        project_id=project_id,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return run_id


def _finish_hygiene_run(namespace: str, run_id: str, summary: dict) -> None:
    neo4j_client.execute_query(
        """
        MATCH (r:HygieneRun {namespace: $namespace, id: $run_id})
        SET r.status = "completed",
            r.completed_at = datetime($completed_at),
            r.decay_count = $decay_count,
            r.duplicate_group_count = $duplicate_group_count,
            r.duplicate_resolved_count = $duplicate_resolved_count,
            r.retention_count = $retention_count
        """,
        namespace=namespace,
        run_id=run_id,
        completed_at=datetime.now(timezone.utc).isoformat(),
        decay_count=summary["decay"]["count"],
        duplicate_group_count=summary["duplicates"]["group_count"],
        duplicate_resolved_count=summary["duplicates"]["resolved_count"],
        retention_count=summary["retention"]["total_count"],
    )


def _resolve_duplicate_mode(namespace: str, label: str, project_id: Optional[str] = None) -> str:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (p:DuplicateMergePolicy)
        WHERE p.namespace IN ["global", $namespace]
          AND p.target_label = $label
          AND (
            $project_id IS NULL
            OR p.project_id IS NULL
            OR p.project_id = "global"
            OR p.project_id = $project_id
          )
        RETURN p.mode AS mode
        ORDER BY
          CASE WHEN p.namespace = $namespace THEN 0 ELSE 1 END,
          CASE WHEN p.project_id = $project_id THEN 0 WHEN p.project_id = "global" THEN 1 ELSE 2 END
        LIMIT 1
        """,
        namespace=namespace,
        label=label,
        project_id=project_id,
    )

    if records:
        return records[0]["mode"] or "soft"
    return "soft"


def compute_decay(
    namespace: str,
    project_id: Optional[str] = None,
    decay_window_days: int = 30,
    decay_weight: float = 0.5,
    dry_run: bool = False,
) -> Dict[str, object]:
    count_query = """
    MATCH (n)
    WHERE n.namespace = $namespace
      AND (n:Episode OR n:Fact OR n:Rule OR n:Insight OR n:Preference OR n:MemoryBlock)
      AND (
        $project_id IS NULL
        OR n.project_id IS NULL
        OR n.project_id = "global"
        OR n.project_id = $project_id
      )
      AND coalesce(n.timestamp, n.applied_at, n.created_at, n.updated_at) IS NOT NULL
      AND coalesce(n.archived, false) = false
    WITH n, duration.between(coalesce(n.timestamp, n.applied_at, n.created_at, n.updated_at), datetime()).days AS age_days
    WHERE age_days >= 0
    RETURN count(n) AS count
    """

    records, _, _ = neo4j_client.execute_query(
        count_query,
        namespace=namespace,
        project_id=project_id,
    )
    count = int(records[0]["count"]) if records else 0

    if not dry_run:
        update_query = """
        MATCH (n)
        WHERE n.namespace = $namespace
          AND (n:Episode OR n:Fact OR n:Rule OR n:Insight OR n:Preference OR n:MemoryBlock)
          AND (
            $project_id IS NULL
            OR n.project_id IS NULL
            OR n.project_id = "global"
            OR n.project_id = $project_id
          )
          AND coalesce(n.timestamp, n.applied_at, n.created_at, n.updated_at) IS NOT NULL
          AND coalesce(n.archived, false) = false
        WITH n, duration.between(coalesce(n.timestamp, n.applied_at, n.created_at, n.updated_at), datetime()).days AS age_days
        WHERE age_days >= 0
        WITH n, age_days,
             CASE
               WHEN age_days >= $decay_window_days THEN 1.0
               ELSE toFloat(age_days) / toFloat($decay_window_days)
             END AS stale_score
        SET n.age_days = age_days,
            n.stale_score = stale_score,
            n.effective_importance = coalesce(n.importance, 0.5) * (1.0 - (stale_score * $decay_weight)),
            n.last_decay_at = datetime()
        RETURN count(n) AS count
        """
        neo4j_client.execute_query(
            update_query,
            namespace=namespace,
            project_id=project_id,
            decay_window_days=decay_window_days,
            decay_weight=decay_weight,
        )

    return {
        "namespace": namespace,
        "project_id": project_id,
        "count": count,
        "dry_run": dry_run,
        "decay_window_days": decay_window_days,
        "decay_weight": decay_weight,
    }


def find_duplicate_groups(
    namespace: str,
    project_id: Optional[str] = None,
    persist: bool = True,
) -> Dict[str, object]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n)
        WHERE n.namespace = $namespace
          AND (n:Fact OR n:Rule OR n:Insight OR n:Preference OR n:MemoryBlock)
          AND (
            $project_id IS NULL
            OR n.project_id IS NULL
            OR n.project_id = "global"
            OR n.project_id = $project_id
          )
          AND coalesce(n.archived, false) = false
        RETURN labels(n) AS labels,
               n.id AS id,
               n.namespace AS namespace,
               n.project_id AS project_id,
               coalesce(n.content, n.summary, n.name) AS text,
               (coalesce(n.confidence_score, 0.5) + coalesce(n.importance, 0.5) + coalesce(n.effective_importance, 0.5)) AS quality
        """,
        namespace=namespace,
        project_id=project_id,
    )

    grouped: Dict[str, List[dict]] = {}
    for row in records:
        label = row["labels"][0]
        text = row["text"] or ""
        normalized = _normalize_text(text)
        if len(normalized) < 8:
            continue
        key = f"{label}|{normalized}"
        grouped.setdefault(key, []).append(dict(row))

    duplicate_groups = []
    for key, items in grouped.items():
        if len(items) < 2:
            continue

        label, normalized = key.split("|", 1)
        primary = sorted(items, key=lambda x: (-float(x["quality"]), x["id"]))[0]
        group_id = f"dup_{_slug(namespace + '|' + label + '|' + normalized)}"

        duplicate_groups.append(
            {
                "group_id": group_id,
                "label": label,
                "normalized_text": normalized,
                "primary_id": primary["id"],
                "project_id": primary.get("project_id") or "global",
                "members": [item["id"] for item in items],
            }
        )

        if persist:
            neo4j_client.execute_query(
                """
                MERGE (g:DuplicateGroup {namespace: $namespace, id: $group_id})
                SET g.label = $label,
                    g.normalized_text = $normalized_text,
                    g.primary_id = $primary_id,
                    g.project_id = $project_id,
                    g.duplicate_count = $duplicate_count,
                    g.status = "open",
                    g.last_scanned_at = datetime()
                """,
                namespace=namespace,
                group_id=group_id,
                label=label,
                normalized_text=normalized,
                primary_id=primary["id"],
                project_id=primary.get("project_id") or "global",
                duplicate_count=len(items),
            )

            for member_id in [item["id"] for item in items]:
                neo4j_client.execute_query(
                    """
                    MATCH (g:DuplicateGroup {namespace: $namespace, id: $group_id})
                    MATCH (n {namespace: $namespace, id: $member_id})
                    WHERE $label IN labels(n)
                    MERGE (g)-[:HAS_DUPLICATE]->(n)
                    SET n.duplicate_group_id = $group_id,
                        n.duplicate_hash = $group_id
                    """,
                    namespace=namespace,
                    group_id=group_id,
                    member_id=member_id,
                    label=label,
                )

    return {
        "namespace": namespace,
        "project_id": project_id,
        "group_count": len(duplicate_groups),
        "groups": duplicate_groups,
    }


def merge_duplicate_group(
    namespace: str,
    group_id: str,
    mode: str = "soft",
) -> Dict[str, object]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (g:DuplicateGroup {namespace: $namespace, id: $group_id})-[:HAS_DUPLICATE]->(n)
        RETURN g.primary_id AS primary_id,
               g.label AS label,
               collect(n.id) AS member_ids
        """,
        namespace=namespace,
        group_id=group_id,
    )

    if not records:
        raise ValueError(f"Duplicate group not found: {namespace}/{group_id}")

    row = records[0]
    primary_id = row["primary_id"]
    label = row["label"]
    member_ids = row["member_ids"]

    resolved_count = 0

    for duplicate_id in member_ids:
        if duplicate_id == primary_id:
            continue

        neo4j_client.execute_query(
            """
            MATCH (dup {namespace: $namespace, id: $duplicate_id})-[:PROMOTED_FROM]->(c)
            MATCH (primary {namespace: $namespace, id: $primary_id})
            WHERE $label IN labels(dup) AND $label IN labels(primary)
            MERGE (primary)-[:PROMOTED_FROM]->(c)
            """,
            namespace=namespace,
            duplicate_id=duplicate_id,
            primary_id=primary_id,
            label=label,
        )

        if mode == "hard":
            neo4j_client.execute_query(
                """
                MATCH (dup {namespace: $namespace, id: $duplicate_id})
                WHERE $label IN labels(dup)
                DETACH DELETE dup
                """,
                namespace=namespace,
                duplicate_id=duplicate_id,
                label=label,
            )
        else:
            neo4j_client.execute_query(
                """
                MATCH (dup {namespace: $namespace, id: $duplicate_id})
                MATCH (primary {namespace: $namespace, id: $primary_id})
                WHERE $label IN labels(dup) AND $label IN labels(primary)
                MERGE (dup)-[:DUPLICATE_OF]->(primary)
                SET dup.archived = true,
                    dup.archived_at = datetime(),
                    dup.archived_reason = "duplicate_soft_merge",
                    dup.merged_into = $primary_id
                """,
                namespace=namespace,
                duplicate_id=duplicate_id,
                primary_id=primary_id,
                label=label,
            )

        resolved_count += 1

    neo4j_client.execute_query(
        """
        MATCH (g:DuplicateGroup {namespace: $namespace, id: $group_id})
        SET g.status = "resolved",
            g.resolution_mode = $mode,
            g.resolved_at = datetime()
        """,
        namespace=namespace,
        group_id=group_id,
        mode=mode,
    )

    return {
        "namespace": namespace,
        "group_id": group_id,
        "primary_id": primary_id,
        "resolved_count": resolved_count,
        "mode": mode,
    }


def run_hygiene(
    namespace: str,
    project_id: Optional[str] = None,
    decay_window_days: int = 30,
    decay_weight: float = 0.5,
    dry_run: bool = False,
    resolve_duplicates: bool = True,
    apply_retention_rules: bool = True,
    snapshot_health: bool = True,
) -> Dict[str, object]:
    run_id = _create_hygiene_run(namespace=namespace, project_id=project_id)

    decay = compute_decay(
        namespace=namespace,
        project_id=project_id,
        decay_window_days=decay_window_days,
        decay_weight=decay_weight,
        dry_run=dry_run,
    )

    duplicates = find_duplicate_groups(
        namespace=namespace,
        project_id=project_id,
        persist=not dry_run,
    )

    resolved_count = 0
    if resolve_duplicates and not dry_run:
        for group in duplicates["groups"]:
            mode = _resolve_duplicate_mode(
                namespace=namespace,
                label=group["label"],
                project_id=project_id,
            )

            if mode == "ignore":
                continue

            result = merge_duplicate_group(
                namespace=namespace,
                group_id=group["group_id"],
                mode=mode,
            )
            resolved_count += int(result["resolved_count"])

    retention = {
        "namespace": namespace,
        "project_id": project_id,
        "dry_run": dry_run,
        "total_count": 0,
        "rules": [],
    }
    if apply_retention_rules:
        retention = apply_retention(
            namespace=namespace,
            project_id=project_id,
            dry_run=dry_run,
        )

    health = None
    if snapshot_health and not dry_run:
        health = snapshot_namespace_health(namespace=namespace)

    summary = {
        "namespace": namespace,
        "project_id": project_id,
        "run_id": run_id,
        "dry_run": dry_run,
        "decay": decay,
        "duplicates": {
            "group_count": duplicates["group_count"],
            "resolved_count": resolved_count,
        },
        "retention": retention,
        "health_snapshot": health,
    }

    _finish_hygiene_run(namespace=namespace, run_id=run_id, summary=summary)
    return summary

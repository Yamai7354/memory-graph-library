from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.db import neo4j_client


def get_namespace_health(namespace: str) -> Dict[str, Any]:
    node_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n) WHERE n.namespace = $namespace
        RETURN count(n) AS node_count
        """,
        namespace=namespace,
    )

    review_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        WHERE r.status = "pending"
        RETURN count(r) AS pending_review_count
        """,
        namespace=namespace,
    )

    duplicate_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (d:DuplicateGroup {namespace: $namespace})
        WHERE d.status = "open"
        RETURN count(d) AS duplicate_group_count
        """,
        namespace=namespace,
    )

    stale_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n) WHERE n.namespace = $namespace
          AND n.stale_score >= 1.0
        RETURN count(n) AS stale_count
        """,
        namespace=namespace,
    )

    idx_records, _, _ = neo4j_client.execute_query("SHOW INDEXES")

    return {
        "namespace": namespace,
        "node_count": int(node_records[0]["node_count"]) if node_records else 0,
        "pending_review_count": int(review_records[0]["pending_review_count"]) if review_records else 0,
        "duplicate_group_count": int(duplicate_records[0]["duplicate_group_count"]) if duplicate_records else 0,
        "stale_count": int(stale_records[0]["stale_count"]) if stale_records else 0,
        "indexes": [
            {
                "name": r.get("name"),
                "type": r.get("type"),
                "state": r.get("state"),
            }
            for r in idx_records
        ],
    }


def snapshot_namespace_health(namespace: str) -> Dict[str, Any]:
    health = get_namespace_health(namespace=namespace)
    neo4j_client.execute_query(
        """
        MERGE (r:NamespaceHealthReport {namespace: $namespace, id: randomUUID()})
        SET r.node_count = $node_count,
            r.pending_review_count = $pending_review_count,
            r.duplicate_group_count = $duplicate_group_count,
            r.created_at = datetime()
        """,
        namespace=namespace,
        node_count=health["node_count"],
        pending_review_count=health["pending_review_count"],
        duplicate_group_count=health["duplicate_group_count"],
    )
    return health


def get_graph_metrics() -> Dict[str, Any]:
    alert_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (a:AlertEvent)
        WHERE a.status = "open"
        RETURN count(*) AS count
        """
    )

    job_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (j:AutomationJob)
        WHERE j.enabled = true
        RETURN count(*) AS count
        """
    )

    node_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n)
        RETURN count(n) AS count
        """
    )

    rel_records, _, _ = neo4j_client.execute_query(
        """
        MATCH ()-[r]->()
        RETURN count(r) AS count
        """
    )

    review_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem)
        WHERE r.status = "pending"
        RETURN count(r) AS count
        """
    )

    status_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (c:PromotionCandidate)
        RETURN c.status AS status, count(c) AS count
        ORDER BY count DESC
        """
    )

    ns_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n)
        WHERE n.namespace IS NOT NULL
        RETURN n.namespace AS namespace, count(n) AS count
        ORDER BY count DESC
        """
    )

    idx_records, _, _ = neo4j_client.execute_query("SHOW INDEXES")

    return {
        "node_count": int(node_records[0]["count"]) if node_records else 0,
        "relationship_count": int(rel_records[0]["count"]) if rel_records else 0,
        "pending_review_count": int(review_records[0]["count"]) if review_records else 0,
        "open_alert_count": int(alert_records[0]["count"]) if alert_records else 0,
        "enabled_automation_job_count": int(job_records[0]["count"]) if job_records else 0,
        "candidate_status_counts": [dict(r) for r in status_records],
        "namespace_counts": [dict(r) for r in ns_records],
        "indexes": [
            {
                "name": r.get("name"),
                "type": r.get("type"),
                "state": r.get("state"),
                "populationPercent": r.get("populationPercent"),
            }
            for r in idx_records
        ],
    }

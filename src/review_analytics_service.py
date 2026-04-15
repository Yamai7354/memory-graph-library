from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict

from src.db import neo4j_client


def get_review_analytics(namespace: str) -> Dict[str, Any]:
    pending_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        WHERE r.status = "pending"
        RETURN count(*) AS count
        """,
        namespace=namespace,
    )

    status_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        RETURN r.status AS status, count(*) AS count
        ORDER BY count DESC
        """,
        namespace=namespace,
    )

    type_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        RETURN r.candidate_type AS candidate_type, count(*) AS count
        ORDER BY count DESC
        """,
        namespace=namespace,
    )

    reason_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        RETURN r.reason AS reason, count(*) AS count
        ORDER BY count DESC
        """,
        namespace=namespace,
    )

    age_bucket_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        WHERE r.status = "pending"
        WITH duration.between(r.created_at, datetime()).hours AS age_hours
        RETURN
          CASE
            WHEN age_hours < 24 THEN "lt_24h"
            WHEN age_hours < 72 THEN "24_to_72h"
            ELSE "gt_72h"
          END AS bucket,
          count(*) AS count
        ORDER BY bucket
        """,
        namespace=namespace,
    )

    avg_age_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        WHERE r.status = "pending"
        WITH duration.between(r.created_at, datetime()).hours AS age_hours
        RETURN avg(age_hours) AS avg_pending_age_hours
        """,
        namespace=namespace,
    )

    return {
        "namespace": namespace,
        "pending_count": int(pending_records[0]["count"]) if pending_records else 0,
        "status_counts": [dict(r) for r in status_records],
        "candidate_type_counts": [dict(r) for r in type_records],
        "reason_counts": [dict(r) for r in reason_records],
        "age_buckets": [dict(r) for r in age_bucket_records],
        "avg_pending_age_hours": float(avg_age_records[0]["avg_pending_age_hours"] or 0.0) if avg_age_records else 0.0,
    }


def snapshot_review_analytics(namespace: str) -> Dict[str, Any]:
    snapshot = get_review_analytics(namespace=namespace)
    snapshot_id = f"review_analytics_{namespace}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    neo4j_client.execute_query(
        """
        MERGE (s:ReviewAnalyticsSnapshot {namespace: $namespace, id: $snapshot_id})
        SET s.created_at = datetime($created_at),
            s.pending_count = $pending_count,
            s.avg_pending_age_hours = $avg_pending_age_hours,
            s.status_counts = $status_counts,
            s.candidate_type_counts = $candidate_type_counts,
            s.reason_counts = $reason_counts,
            s.age_buckets = $age_buckets
        """,
        namespace=namespace,
        snapshot_id=snapshot_id,
        created_at=datetime.now(timezone.utc).isoformat(),
        pending_count=snapshot["pending_count"],
        avg_pending_age_hours=snapshot["avg_pending_age_hours"],
        status_counts=json.dumps(snapshot["status_counts"]),
        candidate_type_counts=json.dumps(snapshot["candidate_type_counts"]),
        reason_counts=json.dumps(snapshot["reason_counts"]),
        age_buckets=json.dumps(snapshot["age_buckets"]),
    )

    return {"snapshot_id": snapshot_id, **snapshot}

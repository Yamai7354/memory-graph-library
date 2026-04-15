from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from src.db import neo4j_client


def ensure_review_queue(namespace: str, project_id: str) -> None:
    neo4j_client.execute_query(
        """
        MERGE (q:ReviewQueue {namespace: $namespace, id: $queue_id})
        SET q.project_id = $project_id,
            q.name = "Default Review Queue"
        """,
        namespace=namespace,
        queue_id=f"review_queue_{project_id}",
        project_id=project_id,
    )


def enqueue_candidate_for_review(
    namespace: str,
    candidate_id: str,
    candidate_type: str,
    text: str,
    confidence: float,
    project_id: str,
    reason: str,
) -> str:
    ensure_review_queue(namespace=namespace, project_id=project_id)
    review_item_id = f"review_{candidate_id}"

    neo4j_client.execute_query(
        """
        MATCH (c:PromotionCandidate {namespace: $namespace, id: $candidate_id})
        MATCH (q:ReviewQueue {namespace: $namespace, id: $queue_id})

        MERGE (r:ReviewItem {namespace: $namespace, id: $review_item_id})
        SET r.project_id = $project_id,
            r.candidate_type = $candidate_type,
            r.text = $text,
            r.confidence = $confidence,
            r.reason = $reason,
            r.status = "pending",
            r.created_at = datetime($created_at)

        MERGE (q)-[:HAS_ITEM]->(r)
        MERGE (r)-[:REVIEWS]->(c)

        SET c.status = "pending_review"
        """,
        namespace=namespace,
        candidate_id=candidate_id,
        queue_id=f"review_queue_{project_id}",
        review_item_id=review_item_id,
        project_id=project_id,
        candidate_type=candidate_type,
        text=text,
        confidence=confidence,
        reason=reason,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return review_item_id


def list_review_items(namespace: str, status: str = "pending") -> List[Dict[str, Any]]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        WHERE $status IS NULL OR r.status = $status
        RETURN r.id AS id,
               r.project_id AS project_id,
               r.candidate_type AS candidate_type,
               r.text AS text,
               r.confidence AS confidence,
               r.reason AS reason,
               r.status AS status
        ORDER BY r.created_at ASC
        """,
        namespace=namespace,
        status=status,
    )
    return [dict(r) for r in records]


def decide_review_item(
    namespace: str,
    review_item_id: str,
    decision: str,
    decided_by: str,
    notes: str | None = None,
) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace, id: $review_item_id})-[:REVIEWS]->(c:PromotionCandidate)
        SET r.status = $decision,
            r.decided_by = $decided_by,
            r.decided_at = datetime($decided_at),
            r.notes = $notes,
            c.status = CASE WHEN $decision = "approved" THEN "review_approved" ELSE "review_rejected" END
        RETURN r.id AS review_item_id,
               c.id AS candidate_id,
               c.candidate_type AS candidate_type,
               c.text AS text,
               c.confidence AS confidence,
               c.project_id AS project_id,
               r.status AS status
        """,
        namespace=namespace,
        review_item_id=review_item_id,
        decision=decision,
        decided_by=decided_by,
        decided_at=datetime.now(timezone.utc).isoformat(),
        notes=notes,
    )
    if not records:
        raise ValueError(f"Review item not found: {namespace}/{review_item_id}")
    return dict(records[0])

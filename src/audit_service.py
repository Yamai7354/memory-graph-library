from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.db import neo4j_client


def _slug(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def log_promotion_decision(
    namespace: str,
    project_id: str,
    batch_id: str,
    candidate_id: str,
    candidate_type: str,
    text: str,
    confidence: float,
    decision: str,
    reason: str,
    target_label: Optional[str] = None,
    target_id: Optional[str] = None,
) -> str:
    decision_id = f"prom_dec_{_slug('|'.join([namespace, batch_id, candidate_id, decision, reason]))}"

    neo4j_client.execute_query(
        """
        MATCH (c:PromotionCandidate {namespace: $namespace, id: $candidate_id})
        MERGE (d:PromotionDecisionLog {namespace: $namespace, id: $decision_id})
        SET d.project_id = $project_id,
            d.batch_id = $batch_id,
            d.candidate_id = $candidate_id,
            d.candidate_type = $candidate_type,
            d.text = $text,
            d.confidence = $confidence,
            d.decision = $decision,
            d.reason = $reason,
            d.target_label = $target_label,
            d.target_id = $target_id,
            d.created_at = datetime($created_at)

        MERGE (d)-[:DECIDES]->(c)
        """,
        namespace=namespace,
        decision_id=decision_id,
        project_id=project_id,
        batch_id=batch_id,
        candidate_id=candidate_id,
        candidate_type=candidate_type,
        text=text,
        confidence=confidence,
        decision=decision,
        reason=reason,
        target_label=target_label,
        target_id=target_id,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return decision_id


def get_promotion_decision(namespace: str, decision_id: str) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (d:PromotionDecisionLog {namespace: $namespace, id: $decision_id})
        RETURN d.id AS id,
               d.project_id AS project_id,
               d.batch_id AS batch_id,
               d.candidate_id AS candidate_id,
               d.candidate_type AS candidate_type,
               d.text AS text,
               d.confidence AS confidence,
               d.decision AS decision,
               d.reason AS reason,
               d.target_label AS target_label,
               d.target_id AS target_id,
               d.created_at AS created_at
        """,
        namespace=namespace,
        decision_id=decision_id,
    )
    if not records:
        raise ValueError(f"Promotion decision not found: {namespace}/{decision_id}")
    return dict(records[0])


def create_retrieval_trace(
    namespace: str,
    project_id: Optional[str],
    query_text: Optional[str],
    limit: int,
) -> str:
    trace_id = f"trace_{_slug('|'.join([namespace, project_id or 'global', query_text or '', str(limit), datetime.now(timezone.utc).isoformat()]))}"

    neo4j_client.execute_query(
        """
        MERGE (t:RetrievalTrace {namespace: $namespace, id: $trace_id})
        SET t.project_id = coalesce($project_id, "global"),
            t.query_text = $query_text,
            t.limit = $limit,
            t.created_at = datetime($created_at)
        """,
        namespace=namespace,
        trace_id=trace_id,
        project_id=project_id,
        query_text=query_text,
        limit=limit,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return trace_id


def add_retrieval_trace_items(
    namespace: str,
    trace_id: str,
    results: List[Dict[str, Any]],
) -> None:
    for idx, item in enumerate(results, start=1):
        trace_item_id = f"{trace_id}_item_{idx:03d}"

        neo4j_client.execute_query(
            """
            MATCH (t:RetrievalTrace {namespace: $namespace, id: $trace_id})
            MERGE (i:RetrievalTraceItem {namespace: $namespace, id: $trace_item_id})
            SET i.project_id = $project_id,
                i.target_id = $target_id,
                i.target_labels = $target_labels,
                i.memory_text = $memory_text,
                i.rank = $rank,
                i.memory_score = $memory_score,
                i.score_breakdown = $score_breakdown,
                i.created_at = datetime($created_at)

            MERGE (t)-[:HAS_ITEM]->(i)
            """,
            namespace=namespace,
            trace_id=trace_id,
            trace_item_id=trace_item_id,
            project_id=item.get("project_id"),
            target_id=item["id"],
            target_labels=item["labels"],
            memory_text=item["memory_text"],
            rank=idx,
            memory_score=item["memory_score"],
            score_breakdown=json.dumps(item.get("score_breakdown", {})),
            created_at=datetime.now(timezone.utc).isoformat(),
        )


def get_retrieval_trace(namespace: str, trace_id: str) -> Dict[str, Any]:
    trace_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (t:RetrievalTrace {namespace: $namespace, id: $trace_id})
        RETURN t.id AS id,
               t.project_id AS project_id,
               t.query_text AS query_text,
               t.limit AS limit,
               t.created_at AS created_at
        """,
        namespace=namespace,
        trace_id=trace_id,
    )
    if not trace_records:
        raise ValueError(f"Retrieval trace not found: {namespace}/{trace_id}")

    item_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (:RetrievalTrace {namespace: $namespace, id: $trace_id})-[:HAS_ITEM]->(i:RetrievalTraceItem)
        RETURN i.id AS id,
               i.target_id AS target_id,
               i.target_labels AS target_labels,
               i.memory_text AS memory_text,
               i.rank AS rank,
               i.memory_score AS memory_score,
               i.score_breakdown AS score_breakdown
        ORDER BY i.rank ASC
        """,
        namespace=namespace,
        trace_id=trace_id,
    )

    trace = dict(trace_records[0])
    trace["items"] = [
        {**dict(r), "score_breakdown": json.loads(r["score_breakdown"]) if r["score_breakdown"] else {}}
        for r in item_records
    ]
    return trace

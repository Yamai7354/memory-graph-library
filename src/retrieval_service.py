from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from src.audit_service import add_retrieval_trace_items, create_retrieval_trace
from src.db import neo4j_client
from src.embedding_service import embedding_provider
from src.models import RetrievalResult


FULLTEXT_INDEX = "memory_text_ft"
VECTOR_INDEXES = [
    "memoryblock_embedding_idx",
    "fact_embedding_idx",
    "rule_embedding_idx",
    "insight_embedding_idx",
    "preference_embedding_idx",
]


def _scope_allowed(row_namespace: str, row_project_id: Optional[str], namespace: str, project_id: Optional[str]) -> bool:
    if row_namespace != namespace:
        return False
    if project_id is None:
        return True
    return row_project_id in (None, "global", project_id)


def _normalize_scores(raw: Dict[Tuple[str, str], float]) -> Dict[Tuple[str, str], float]:
    if not raw:
        return {}
    max_score = max(raw.values()) or 1.0
    return {key: value / max_score for key, value in raw.items()}


def _metadata_candidates(namespace: str, project_id: Optional[str], limit: int) -> Dict[Tuple[str, str], Dict[str, object]]:
    query = """
    MATCH (n)
    WHERE
      (n:MemoryBlock OR n:Episode OR n:Concept OR n:Workflow OR n:Preference OR n:Insight OR n:Fact OR n:Rule)
      AND n.namespace = $namespace
      AND (
        $project_id IS NULL
        OR n.project_id IS NULL
        OR n.project_id = "global"
        OR n.project_id = $project_id
      )
      AND coalesce(n.archived, false) = false
    WITH n,
         coalesce(n.effective_importance, n.importance, 0.5) AS importance,
         coalesce(n.recency_score, 0.5) AS recency,
         coalesce(n.relevance_score, 0.5) AS relevance,
         coalesce(n.confidence_score, 0.5) AS confidence
    RETURN labels(n) AS labels,
           n.id AS id,
           n.namespace AS namespace,
           n.project_id AS project_id,
           coalesce(n.summary, n.content, n.name) AS memory_text,
           (importance * 0.30 + recency * 0.20 + relevance * 0.30 + confidence * 0.20) AS metadata_score
    ORDER BY metadata_score DESC
    LIMIT $limit
    """

    with neo4j_client.session() as session:
        result = session.run(query, namespace=namespace, project_id=project_id, limit=limit)
        out: Dict[Tuple[str, str], Dict[str, object]] = {}

        for row in result:
            key = (row["namespace"], row["id"])
            out[key] = {
                "labels": row["labels"],
                "id": row["id"],
                "namespace": row["namespace"],
                "project_id": row["project_id"],
                "memory_text": row["memory_text"],
                "metadata_score": float(row["metadata_score"]),
                "fulltext_score": 0.0,
                "vector_score": 0.0,
            }
        return out


def _fulltext_candidates(query_text: str, namespace: str, project_id: Optional[str], limit: int) -> Dict[Tuple[str, str], Dict[str, object]]:
    with neo4j_client.session() as session:
        rows = session.run(
            """
            CALL db.index.fulltext.queryNodes($index_name, $query_text, {limit: $limit})
            YIELD node, score
            RETURN labels(node) AS labels,
                   node.id AS id,
                   node.namespace AS namespace,
                   node.project_id AS project_id,
                   coalesce(node.summary, node.content, node.name) AS memory_text,
                   score AS raw_score
            """,
            index_name=FULLTEXT_INDEX,
            query_text=query_text,
            limit=limit,
        )

        raw_scores: Dict[Tuple[str, str], float] = {}
        cache: Dict[Tuple[str, str], Dict[str, object]] = {}

        for row in rows:
            key = (row["namespace"], row["id"])
            if not _scope_allowed(row["namespace"], row["project_id"], namespace, project_id):
                continue

            raw_scores[key] = float(row["raw_score"])
            cache[key] = {
                "labels": row["labels"],
                "id": row["id"],
                "namespace": row["namespace"],
                "project_id": row["project_id"],
                "memory_text": row["memory_text"],
            }

        norm = _normalize_scores(raw_scores)
        return {
            key: {
                **cache[key],
                "metadata_score": 0.0,
                "fulltext_score": norm.get(key, 0.0),
                "vector_score": 0.0,
            }
            for key in cache
        }


def _vector_candidates(query_text: str, namespace: str, project_id: Optional[str], limit: int) -> Dict[Tuple[str, str], Dict[str, object]]:
    query_vector = embedding_provider.embed_text(query_text)
    cache: Dict[Tuple[str, str], Dict[str, object]] = {}

    with neo4j_client.session() as session:
        for index_name in VECTOR_INDEXES:
            try:
                rows = session.run(
                    """
                    CALL db.index.vector.queryNodes($index_name, $limit, $query_vector)
                    YIELD node, score
                    RETURN labels(node) AS labels,
                           node.id AS id,
                           node.namespace AS namespace,
                           node.project_id AS project_id,
                           coalesce(node.summary, node.content, node.name) AS memory_text,
                           score AS vector_score
                    """,
                    index_name=index_name,
                    limit=limit,
                    query_vector=query_vector,
                )

                for row in rows:
                    key = (row["namespace"], row["id"])
                    if not _scope_allowed(row["namespace"], row["project_id"], namespace, project_id):
                        continue

                    previous = cache.get(key, {})
                    cache[key] = {
                        "labels": row["labels"],
                        "id": row["id"],
                        "namespace": row["namespace"],
                        "project_id": row["project_id"],
                        "memory_text": row["memory_text"],
                        "metadata_score": 0.0,
                        "fulltext_score": 0.0,
                        "vector_score": max(float(row["vector_score"]), float(previous.get("vector_score", 0.0))),
                    }
            except Exception:
                continue

    return cache


def get_memory_candidates(
    namespace: str,
    project_id: Optional[str] = None,
    query_text: Optional[str] = None,
    limit: int = 20,
) -> List[RetrievalResult]:
    combined = _metadata_candidates(namespace=namespace, project_id=project_id, limit=max(limit * 3, 30))

    if query_text:
        for source in (
            _fulltext_candidates(query_text, namespace, project_id, max(limit * 3, 30)),
            _vector_candidates(query_text, namespace, project_id, max(limit * 3, 30)),
        ):
            for key, value in source.items():
                if key not in combined:
                    combined[key] = value
                else:
                    combined[key]["fulltext_score"] = max(float(combined[key].get("fulltext_score", 0.0)), float(value.get("fulltext_score", 0.0)))
                    combined[key]["vector_score"] = max(float(combined[key].get("vector_score", 0.0)), float(value.get("vector_score", 0.0)))

    results: List[RetrievalResult] = []

    for value in combined.values():
        metadata_score = float(value.get("metadata_score", 0.0))
        fulltext_score = float(value.get("fulltext_score", 0.0))
        vector_score = float(value.get("vector_score", 0.0))
        scope_bonus = 0.10 if project_id and value.get("project_id") == project_id else 0.05 if value.get("project_id") == "global" else 0.0

        if query_text:
            memory_score = metadata_score * 0.35 + fulltext_score * 0.25 + vector_score * 0.30 + scope_bonus * 1.0
        else:
            memory_score = metadata_score + scope_bonus

        results.append(
            RetrievalResult(
                labels=value["labels"],
                id=value["id"],
                namespace=value["namespace"],
                project_id=value.get("project_id"),
                memory_text=value["memory_text"],
                memory_score=round(memory_score, 6),
                score_breakdown={
                    "metadata": round(metadata_score, 6),
                    "fulltext": round(fulltext_score, 6),
                    "vector": round(vector_score, 6),
                    "scope_bonus": round(scope_bonus, 6),
                },
            )
        )

    results.sort(key=lambda item: item.memory_score, reverse=True)
    return results[:limit]


def get_memory_candidates_with_trace(
    namespace: str,
    project_id: Optional[str] = None,
    query_text: Optional[str] = None,
    limit: int = 20,
) -> tuple[str, List[RetrievalResult]]:
    results = get_memory_candidates(
        namespace=namespace,
        project_id=project_id,
        query_text=query_text,
        limit=limit,
    )

    trace_id = create_retrieval_trace(
        namespace=namespace,
        project_id=project_id,
        query_text=query_text,
        limit=limit,
    )

    add_retrieval_trace_items(
        namespace=namespace,
        trace_id=trace_id,
        results=[
            {
                "id": r.id,
                "labels": r.labels,
                "project_id": r.project_id,
                "memory_text": r.memory_text,
                "memory_score": r.memory_score,
                "score_breakdown": r.score_breakdown,
            }
            for r in results
        ],
    )

    return trace_id, results

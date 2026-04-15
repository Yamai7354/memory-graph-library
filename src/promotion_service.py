from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from src.audit_service import log_promotion_decision
from src.db import neo4j_client
from src.embedding_service import embedding_provider
from src.review_service import enqueue_candidate_for_review


PREFERENCE_RE = re.compile(r"\bprefer(?:s|red)?\b\s+([^.;\n]+)", re.IGNORECASE)
RULE_MARKERS = ["should ", "must ", "do not ", "don't ", "avoid ", "always ", "never "]


def _slug(text: str) -> str:
    return hashlib.sha1(text.strip().lower().encode("utf-8")).hexdigest()[:12]


def _dedupe_candidates(candidates: List[Dict[str, object]]) -> List[Dict[str, object]]:
    seen: set[Tuple[str, str]] = set()
    deduped: List[Dict[str, object]] = []
    for candidate in candidates:
        key = (str(candidate["candidate_type"]), str(candidate["text"]).strip().lower())
        if key in seen:
            continue
        seen.add(key)
        deduped.append(candidate)
    return deduped


def list_promotion_candidates(namespace: str, batch_id: str) -> List[Dict[str, object]]:
    with neo4j_client.session() as session:
        rows = session.run(
            """
            MATCH (:PromotionBatch {namespace: $namespace, id: $batch_id})-[:HAS_CANDIDATE]->(c:PromotionCandidate)
            RETURN c.id AS candidate_id,
                   c.candidate_type AS candidate_type,
                   c.text AS text,
                   c.confidence AS confidence,
                   c.status AS status,
                   c.project_id AS project_id
            ORDER BY c.id
            """,
            namespace=namespace,
            batch_id=batch_id,
        )
        return [dict(row) for row in rows]


def generate_promotion_candidates(namespace: str, episode_id: str) -> Dict[str, object]:
    with neo4j_client.session() as session:
        result = session.run(
            """
            MATCH (e:Episode {namespace: $namespace, id: $episode_id})
            OPTIONAL MATCH (e)-[:CONTAINS_EVENT]->(ev:Event)
            RETURN e.summary AS episode_summary,
                   e.project_id AS project_id,
                   e.importance AS importance,
                   collect(ev.summary) AS events
            """,
            namespace=namespace,
            episode_id=episode_id,
        ).single()

        if not result:
            raise ValueError(f"Episode not found: {namespace}/{episode_id}")

        episode_summary = result["episode_summary"] or ""
        project_id = result["project_id"] or "global"
        importance = float(result["importance"] or 0.7)
        events = [event for event in result["events"] if event]

        candidates: List[Dict[str, object]] = []

        if episode_summary.strip():
            candidates.append(
                {
                    "candidate_type": "fact",
                    "text": episode_summary.strip(),
                    "confidence": min(0.95, 0.65 + importance * 0.25),
                }
            )

        for text in [episode_summary] + events:
            for match in PREFERENCE_RE.finditer(text):
                pref_text = match.group(1).strip()
                if pref_text:
                    candidates.append(
                        {
                            "candidate_type": "preference",
                            "text": pref_text,
                            "confidence": 0.80,
                        }
                    )

            lowered = text.lower()
            if any(marker in lowered for marker in RULE_MARKERS):
                candidates.append(
                    {
                        "candidate_type": "rule",
                        "text": text.strip(),
                        "confidence": 0.78,
                    }
                )

            if "always " in lowered or "never " in lowered or "must not " in lowered:
                candidates.append(
                    {
                        "candidate_type": "core",
                        "text": text.strip(),
                        "confidence": 0.82,
                    }
                )

        candidates = _dedupe_candidates(candidates)
        batch_id = f"promotion_batch_{episode_id}"
        now_iso = datetime.now(timezone.utc).isoformat()

        session.run(
            """
            MATCH (e:Episode {namespace: $namespace, id: $episode_id})
            MERGE (b:PromotionBatch {namespace: $namespace, id: $batch_id})
            SET b.created_at = datetime($timestamp),
                b.project_id = $project_id,
                b.status = "generated"

            MERGE (b)-[:DERIVED_FROM]->(e)
            """,
            namespace=namespace,
            episode_id=episode_id,
            batch_id=batch_id,
            timestamp=now_iso,
            project_id=project_id,
        ).consume()

        for idx, candidate in enumerate(candidates, start=1):
            candidate_id = f"{batch_id}_cand_{idx:03d}"
            session.run(
                """
                MATCH (b:PromotionBatch {namespace: $namespace, id: $batch_id})
                MERGE (c:PromotionCandidate {namespace: $namespace, id: $candidate_id})
                SET c.candidate_type = $candidate_type,
                    c.text = $text,
                    c.confidence = $confidence,
                    c.status = "generated",
                    c.project_id = $project_id

                MERGE (b)-[:HAS_CANDIDATE]->(c)
                """,
                namespace=namespace,
                batch_id=batch_id,
                candidate_id=candidate_id,
                candidate_type=candidate["candidate_type"],
                text=candidate["text"],
                confidence=candidate["confidence"],
                project_id=project_id,
            ).consume()

        return {
            "batch_id": batch_id,
            "candidate_count": len(candidates),
            "project_id": project_id,
        }


def _apply_candidate(session, namespace: str, row: Dict[str, object]) -> Dict[str, str]:
    candidate_id = str(row["candidate_id"])
    candidate_type = str(row["candidate_type"])
    text = str(row["text"])
    confidence = float(row["confidence"] or 0.7)
    project_id = str(row["project_id"] or "global")

    embedding = embedding_provider.embed_text(text)
    stable_id = _slug(text)

    if candidate_type == "fact":
        target_label = "Fact"
        target_id = f"fact_{stable_id}"
        set_clause = """
        SET n.content = $text,
            n.summary = $text,
            n.project_id = $project_id,
            n.importance = 0.75,
            n.relevance_score = 0.75,
            n.confidence_score = $confidence,
            n.embedding = $embedding
        """
    elif candidate_type == "preference":
        target_label = "Preference"
        target_id = f"pref_{stable_id}"
        set_clause = """
        SET n.name = $text,
            n.value = "promoted",
            n.project_id = $project_id,
            n.importance = 0.78,
            n.relevance_score = 0.82,
            n.confidence_score = $confidence,
            n.embedding = $embedding
        """
    elif candidate_type == "rule":
        target_label = "Rule"
        target_id = f"rule_{stable_id}"
        set_clause = """
        SET n.content = $text,
            n.project_id = $project_id,
            n.importance = 0.80,
            n.relevance_score = 0.80,
            n.confidence_score = $confidence,
            n.embedding = $embedding
        """
    elif candidate_type == "core":
        target_label = "MemoryBlock"
        target_id = f"core_{stable_id}"
        set_clause = """
        SET n.block_type = "constraints",
            n.content = $text,
            n.project_id = $project_id,
            n.importance = 0.90,
            n.relevance_score = 0.85,
            n.confidence_score = $confidence,
            n.embedding = $embedding
        """
    else:
        return {"target_label": "", "target_id": ""}

    session.run(
        f"""
        MATCH (c:PromotionCandidate {{namespace: $namespace, id: $candidate_id}})
        MERGE (n:{target_label} {{namespace: $namespace, id: $target_id}})
        {set_clause}
        MERGE (n)-[:PROMOTED_FROM]->(c)
        SET c.status = "applied",
            c.applied_at = datetime($applied_at)
        """,
        namespace=namespace,
        candidate_id=candidate_id,
        target_id=target_id,
        text=text,
        project_id=project_id,
        confidence=confidence,
        embedding=embedding,
        applied_at=datetime.now(timezone.utc).isoformat(),
    ).consume()

    return {"target_label": target_label, "target_id": target_id}


def apply_promotion_candidates(
    namespace: str,
    batch_id: str,
    min_confidence: float = 0.0,
    allowed_types: Optional[List[str]] = None,
    require_review_for_types: Optional[List[str]] = None,
) -> Dict[str, object]:
    rows = list_promotion_candidates(namespace=namespace, batch_id=batch_id)
    allowed = set(allowed_types) if allowed_types else None
    review_types = set(require_review_for_types or [])

    applied_count = 0
    review_count = 0
    skipped_type_count = 0

    with neo4j_client.session() as session:
        for row in rows:
            candidate_id = str(row["candidate_id"])
            candidate_type = str(row["candidate_type"])
            confidence = float(row["confidence"] or 0.0)
            status = str(row.get("status") or "generated")
            text = str(row["text"])
            project_id = str(row["project_id"] or "global")

            if status == "applied":
                continue

            if allowed and candidate_type not in allowed:
                skipped_type_count += 1
                log_promotion_decision(
                    namespace=namespace,
                    project_id=project_id,
                    batch_id=batch_id,
                    candidate_id=candidate_id,
                    candidate_type=candidate_type,
                    text=text,
                    confidence=confidence,
                    decision="skipped_type",
                    reason="candidate_type_not_allowed",
                )
                continue

            if candidate_type in review_types:
                enqueue_candidate_for_review(
                    namespace=namespace,
                    candidate_id=candidate_id,
                    candidate_type=candidate_type,
                    text=text,
                    confidence=confidence,
                    project_id=project_id,
                    reason="policy_requires_human_review",
                )
                review_count += 1
                log_promotion_decision(
                    namespace=namespace,
                    project_id=project_id,
                    batch_id=batch_id,
                    candidate_id=candidate_id,
                    candidate_type=candidate_type,
                    text=text,
                    confidence=confidence,
                    decision="queued_review",
                    reason="policy_requires_human_review",
                )
                continue

            if confidence < min_confidence:
                enqueue_candidate_for_review(
                    namespace=namespace,
                    candidate_id=candidate_id,
                    candidate_type=candidate_type,
                    text=text,
                    confidence=confidence,
                    project_id=project_id,
                    reason="low_confidence",
                )
                review_count += 1
                log_promotion_decision(
                    namespace=namespace,
                    project_id=project_id,
                    batch_id=batch_id,
                    candidate_id=candidate_id,
                    candidate_type=candidate_type,
                    text=text,
                    confidence=confidence,
                    decision="queued_review",
                    reason="low_confidence",
                )
                continue

            target = _apply_candidate(session=session, namespace=namespace, row=row)
            applied_count += 1
            log_promotion_decision(
                namespace=namespace,
                project_id=project_id,
                batch_id=batch_id,
                candidate_id=candidate_id,
                candidate_type=candidate_type,
                text=text,
                confidence=confidence,
                decision="applied",
                reason="passed_filters",
                target_label=target["target_label"],
                target_id=target["target_id"],
            )

        session.run(
            """
            MATCH (b:PromotionBatch {namespace: $namespace, id: $batch_id})
            SET b.status = CASE
                WHEN $applied_count > 0 THEN "partially_or_fully_applied"
                ELSE b.status
            END
            """,
            namespace=namespace,
            batch_id=batch_id,
            applied_count=applied_count,
        ).consume()

    return {
        "batch_id": batch_id,
        "applied_count": applied_count,
        "needs_review_count": review_count,
        "skipped_type_count": skipped_type_count,
    }


def apply_review_approved_candidate(namespace: str, candidate_id: str) -> Dict[str, object]:
    with neo4j_client.session() as session:
        row = session.run(
            """
            MATCH (c:PromotionCandidate {namespace: $namespace, id: $candidate_id})
            RETURN c.id AS candidate_id,
                   c.candidate_type AS candidate_type,
                   c.text AS text,
                   c.confidence AS confidence,
                   c.project_id AS project_id
            """,
            namespace=namespace,
            candidate_id=candidate_id,
        ).single()

        if not row:
            raise ValueError(f"Promotion candidate not found: {namespace}/{candidate_id}")

        data = dict(row)
        target = _apply_candidate(session=session, namespace=namespace, row=data)

        log_promotion_decision(
            namespace=namespace,
            project_id=str(data["project_id"] or "global"),
            batch_id="review_approval",
            candidate_id=candidate_id,
            candidate_type=str(data["candidate_type"]),
            text=str(data["text"]),
            confidence=float(data["confidence"] or 0.0),
            decision="applied_from_review",
            reason="human_approved",
            target_label=target["target_label"],
            target_id=target["target_id"],
        )

        return {"candidate_id": candidate_id, "status": "applied_from_review"}


def promote_episode(
    namespace: str,
    episode_id: str,
    auto_apply: bool = True,
) -> Dict[str, object]:
    generated = generate_promotion_candidates(namespace=namespace, episode_id=episode_id)

    if not auto_apply:
        return generated

    applied = apply_promotion_candidates(
        namespace=namespace,
        batch_id=generated["batch_id"],
    )
    return {
        "batch_id": generated["batch_id"],
        "candidate_count": generated["candidate_count"],
        "applied_count": applied["applied_count"],
        "needs_review_count": applied["needs_review_count"],
        "project_id": generated["project_id"],
    }

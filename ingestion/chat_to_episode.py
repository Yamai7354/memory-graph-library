from __future__ import annotations

from datetime import datetime, timezone
from src.db import neo4j_client
from src.models import ChatIngestRequest
from src.namespace_service import ensure_namespace, ensure_project


def ingest_chat_to_episode(payload: ChatIngestRequest) -> None:
    ensure_namespace(namespace_id=payload.namespace, kind="project", parent_id="global")
    ensure_project(namespace_id=payload.namespace, project_id=payload.project_id)

    now_iso = datetime.now(timezone.utc).isoformat()

    with neo4j_client.session() as session:
        session.run(
            """
            MATCH (ns:Namespace {id: $namespace})
            MATCH (p:Project {namespace: $namespace, id: $project_id})

            MERGE (s:Session {namespace: $namespace, id: $session_id})
            ON CREATE SET s.timestamp = datetime($timestamp)
            SET s.project_id = $project_id

            MERGE (e:Episode {namespace: $namespace, id: $episode_id})
            SET e.timestamp = datetime($timestamp),
                e.summary = $summary,
                e.importance = $importance,
                e.recency_score = $recency_score,
                e.relevance_score = $relevance_score,
                e.confidence_score = $confidence_score,
                e.project_id = $project_id

            MERGE (s)-[:PART_OF]->(e)
            MERGE (p)-[:CONTAINS_EPISODE]->(e)
            MERGE (ns)-[:SCOPES]->(e)
            """,
            namespace=payload.namespace,
            project_id=payload.project_id,
            session_id=payload.session_id,
            episode_id=payload.episode_id,
            timestamp=now_iso,
            summary=payload.summary or "Imported chat episode",
            importance=payload.importance,
            recency_score=payload.recency_score,
            relevance_score=payload.relevance_score,
            confidence_score=payload.confidence_score,
        ).consume()

        for index, msg in enumerate(payload.messages, start=1):
            event_id = f"{payload.episode_id}_event_{index:03d}"
            decision_id = f"{payload.episode_id}_decision_{index:03d}"
            output_id = f"{payload.episode_id}_output_{index:03d}"

            session.run(
                """
                MATCH (e:Episode {namespace: $namespace, id: $episode_id})

                MERGE (ev:Event {namespace: $namespace, id: $event_id})
                SET ev.timestamp = datetime($timestamp),
                    ev.type = $role,
                    ev.summary = $content,
                    ev.project_id = $project_id

                MERGE (e)-[:CONTAINS_EVENT]->(ev)
                """,
                namespace=payload.namespace,
                episode_id=payload.episode_id,
                event_id=event_id,
                timestamp=now_iso,
                role=msg.role,
                content=msg.content,
                project_id=payload.project_id,
            ).consume()

            if msg.role == "assistant":
                session.run(
                    """
                    MATCH (ev:Event {namespace: $namespace, id: $event_id})

                    MERGE (d:Decision {namespace: $namespace, id: $decision_id})
                    SET d.summary = "Assistant response generated",
                        d.project_id = $project_id

                    MERGE (o:Output {namespace: $namespace, id: $output_id})
                    SET o.summary = $content,
                        o.project_id = $project_id

                    MERGE (ev)-[:LED_TO]->(d)
                    MERGE (d)-[:PRODUCED]->(o)
                    """,
                    namespace=payload.namespace,
                    event_id=event_id,
                    decision_id=decision_id,
                    output_id=output_id,
                    content=msg.content,
                    project_id=payload.project_id,
                ).consume()

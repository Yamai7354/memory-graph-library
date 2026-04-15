from __future__ import annotations

from datetime import datetime, timezone
from src.db import neo4j_client


def reflect_on_episode(namespace: str, episode_id: str) -> None:
    with neo4j_client.session() as session:
        result = session.run(
            """
            MATCH (e:Episode {namespace: $namespace, id: $episode_id})-[:CONTAINS_EVENT]->(ev:Event)
            RETURN e.summary AS episode_summary,
                   e.project_id AS project_id,
                   collect(ev.summary) AS events
            """,
            namespace=namespace,
            episode_id=episode_id,
        ).single()

        if not result:
            raise ValueError(f"Episode not found: {namespace}/{episode_id}")

        episode_summary = result["episode_summary"] or "No summary"
        project_id = result["project_id"] or "global"
        events = [event for event in result["events"] if event]
        joined = " | ".join(events[:5])

        reflection_id = f"reflection_{episode_id}"
        summary_id = f"summary_{episode_id}"
        insight_id = f"insight_{episode_id}"
        rule_id = f"rule_{episode_id}"

        now_iso = datetime.now(timezone.utc).isoformat()

        reflection_summary = f"Reflection on {episode_id}: {episode_summary}"
        compressed_summary = f"Episode summary: {episode_summary}. Key events: {joined}"
        insight_content = "Useful episodes should preserve meaningful requests, outputs, and reusable decisions."
        rule_content = "Store meaningful interaction summaries and avoid token-level graph spam."

        session.run(
            """
            MATCH (e:Episode {namespace: $namespace, id: $episode_id})

            MERGE (r:Reflection {namespace: $namespace, id: $reflection_id})
            SET r.timestamp = datetime($timestamp),
                r.summary = $reflection_summary,
                r.project_id = $project_id

            MERGE (s:Summary {namespace: $namespace, id: $summary_id})
            SET s.content = $compressed_summary,
                s.project_id = $project_id

            MERGE (i:Insight {namespace: $namespace, id: $insight_id})
            SET i.content = $insight_content,
                i.project_id = $project_id,
                i.importance = 0.75,
                i.relevance_score = 0.8

            MERGE (rule:Rule {namespace: $namespace, id: $rule_id})
            SET rule.content = $rule_content,
                rule.project_id = $project_id

            MERGE (r)-[:DERIVED_FROM]->(e)
            MERGE (r)-[:SUMMARIZES]->(s)
            MERGE (r)-[:GENERALIZES_TO]->(i)
            MERGE (i)-[:SUGGESTS_RULE]->(rule)
            """,
            namespace=namespace,
            episode_id=episode_id,
            reflection_id=reflection_id,
            summary_id=summary_id,
            insight_id=insight_id,
            rule_id=rule_id,
            timestamp=now_iso,
            project_id=project_id,
            reflection_summary=reflection_summary,
            compressed_summary=compressed_summary,
            insight_content=insight_content,
            rule_content=rule_content,
        ).consume()

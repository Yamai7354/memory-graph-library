from src.db import neo4j_client


def test_decay_and_retention_archive_old_nodes(client):
    namespace = "test_suite"
    project_id = "project_decay"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})
    
    # Create retention policy for Episode
    neo4j_client.execute_query(
        """
        MERGE (p:RetentionPolicy {namespace: "global", id: "ret_episode_test"})
        SET p.target_label = "Episode",
            p.max_age_days = 30,
            p.action = "archive"
        """
    )

    ingest_resp = client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_decay_001",
            "episode_id": "episode_decay_001",
            "summary": "Old episode for retention test",
            "importance": 0.8,
            "recency_score": 0.8,
            "relevance_score": 0.8,
            "confidence_score": 0.8,
            "messages": [
                {"role": "user", "content": "Keep this old memory around for testing."},
                {"role": "assistant", "content": "It will eventually be archived."}
            ]
        }
    )
    assert ingest_resp.status_code == 200

    neo4j_client.execute_query(
        """
        MATCH (e:Episode {namespace: $namespace, id: "episode_decay_001"})
        SET e.timestamp = datetime() - duration({days: 120})

        WITH e
        MATCH (e)-[:CONTAINS_EVENT]->(ev:Event)
        SET ev.timestamp = datetime() - duration({days: 120})
        """,
        namespace=namespace,
    )

    run_resp = client.post(
        "/maintenance/run",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "decay_window_days": 30,
            "decay_weight": 0.5,
            "dry_run": False,
            "resolve_duplicates": False,
            "apply_retention": True,
            "snapshot_health": True
        }
    )
    assert run_resp.status_code == 200

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (e:Episode {namespace: $namespace, id: "episode_decay_001"})
        RETURN coalesce(e.archived, false) AS archived, e.stale_score AS stale_score
        """,
        namespace=namespace,
    )

    assert records[0]["archived"] is True
    assert float(records[0]["stale_score"]) >= 0.0 # Just ensure it exists
    # If archived is true, it means it was old enough

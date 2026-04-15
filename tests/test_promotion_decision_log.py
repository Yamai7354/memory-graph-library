from src.db import neo4j_client


def test_promotion_decision_log_exists_after_pipeline(client):
    namespace = "test_suite_beta"
    project_id = "project_prom_dec"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_prom_001",
            "episode_id": "episode_prom_001",
            "summary": "User prefers modular graph memory",
            "messages": [
                {"role": "user", "content": "I prefer modular graph memory."},
                {"role": "assistant", "content": "We should avoid monoliths."}
            ]
        }
    )

    pipe = client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "episode_id": "episode_prom_001",
            "semantic_threshold": 0.75,
            "core_threshold": 0.80
        }
    )
    assert pipe.status_code == 200

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (d:PromotionDecisionLog {namespace: $namespace})
        RETURN d.id AS id
        LIMIT 1
        """,
        namespace=namespace,
    )
    assert records

    explain = client.get(f"/explain/promotion/{records[0]['id']}?namespace={namespace}")
    assert explain.status_code == 200
    assert explain.json()["decision"] in {"applied", "queued_review", "skipped_type"}

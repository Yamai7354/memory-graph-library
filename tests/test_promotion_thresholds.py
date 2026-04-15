from src.db import neo4j_client


def test_low_confidence_candidates_are_quarantined(client):
    namespace = "test_suite_gamma"
    project_id = "project_test_suite_gamma"

    client.post(
        "/namespaces",
        json={
            "id": namespace,
            "kind": "project",
            "description": "Threshold test namespace",
            "parent_id": "global",
        },
    )

    ingest_payload = {
        "namespace": namespace,
        "project_id": project_id,
        "session_id": "session_gamma_001",
        "episode_id": "episode_gamma_001",
        "summary": "User prefers modularity",
        "importance": 0.1,
        "recency_score": 0.5,
        "relevance_score": 0.5,
        "confidence_score": 0.5,
        "messages": [
            {
                "role": "user",
                "content": "I prefer modularity."
            },
            {
                "role": "assistant",
                "content": "We should avoid brittle monoliths."
            }
        ]
    }

    response = client.post("/ingest/chat", json=ingest_payload)
    assert response.status_code == 200

    pipeline_response = client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "episode_id": "episode_gamma_001",
            "reflect_first": True,
            "semantic_threshold": 0.95,
            "core_threshold": 0.95,
        },
    )
    assert pipeline_response.status_code == 200

    data = pipeline_response.json()
    assert data["applied_count"] == 0
    assert data["needs_review_count"] >= 1

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (c:PromotionCandidate {namespace: $namespace})
        WHERE c.status = "pending_review"
        RETURN count(c) AS c
        """,
        namespace=namespace,
    )

    assert records[0]["c"] >= 1

def test_pipeline_promotes_and_retrieves_memory(client):
    namespace = "test_suite"
    project_id = "project_test_suite"

    client.post(
        "/namespaces",
        json={
            "id": namespace,
            "kind": "project",
            "description": "Pipeline test namespace",
            "parent_id": "global",
        },
    )

    ingest_payload = {
        "namespace": namespace,
        "project_id": project_id,
        "session_id": "session_test_001",
        "episode_id": "episode_test_001",
        "summary": "User prefers reusable graph modules for future projects",
        "importance": 0.9,
        "recency_score": 0.95,
        "relevance_score": 0.9,
        "confidence_score": 0.92,
        "messages": [
            {
                "role": "user",
                "content": "I prefer reusable graph modules for future projects."
            },
            {
                "role": "assistant",
                "content": "We should avoid raw transcript spam and use hybrid retrieval."
            }
        ]
    }

    ingest_response = client.post("/ingest/chat", json=ingest_payload)
    assert ingest_response.status_code == 200

    pipeline_response = client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "episode_id": "episode_test_001",
            "reflect_first": True,
            "semantic_threshold": 0.79,
            "core_threshold": 0.81,
        },
    )
    assert pipeline_response.status_code == 200

    pipeline_data = pipeline_response.json()
    assert pipeline_data["generated_candidate_count"] >= 2
    assert pipeline_data["applied_count"] >= 1

    retrieve_response = client.get(
        "/retrieve",
        params={
            "namespace": namespace,
            "project_id": project_id,
            "query_text": "reusable graph modules future projects",
            "limit": 10,
        },
    )
    assert retrieve_response.status_code == 200

    results = retrieve_response.json()["results"]
    assert results

    all_text = " ".join(item["memory_text"].lower() for item in results)
    assert "reusable graph modules" in all_text

def test_retrieval_stays_inside_namespace(client):
    payload_alpha = {
        "namespace": "test_suite",
        "project_id": "project_alpha",
        "session_id": "session_alpha_001",
        "episode_id": "episode_alpha_001",
        "summary": "Alpha project prefers graph modules",
        "importance": 0.9,
        "recency_score": 0.9,
        "relevance_score": 0.9,
        "confidence_score": 0.9,
        "messages": [
            {"role": "user", "content": "Alpha memory about graph modules."},
            {"role": "assistant", "content": "We should keep alpha memory scoped."}
        ]
    }

    payload_beta = {
        "namespace": "test_suite_beta",
        "project_id": "project_beta",
        "session_id": "session_beta_001",
        "episode_id": "episode_beta_001",
        "summary": "Beta project prefers vector search",
        "importance": 0.9,
        "recency_score": 0.9,
        "relevance_score": 0.9,
        "confidence_score": 0.9,
        "messages": [
            {"role": "user", "content": "Beta memory about vector search."},
            {"role": "assistant", "content": "We should keep beta memory scoped."}
        ]
    }

    client.post("/namespaces", json={"id": "test_suite", "kind": "project", "parent_id": "global"})
    client.post("/namespaces", json={"id": "test_suite_beta", "kind": "project", "parent_id": "global"})

    client.post("/ingest/chat", json=payload_alpha)
    client.post("/ingest/chat", json=payload_beta)

    client.post("/pipeline/episode", json={
        "namespace": "test_suite",
        "episode_id": "episode_alpha_001",
        "semantic_threshold": 0.75,
        "core_threshold": 0.80
    })

    client.post("/pipeline/episode", json={
        "namespace": "test_suite_beta",
        "episode_id": "episode_beta_001",
        "semantic_threshold": 0.75,
        "core_threshold": 0.80
    })

    response = client.get(
        "/retrieve",
        params={
            "namespace": "test_suite",
            "project_id": "project_alpha",
            "query_text": "vector search beta",
            "limit": 20,
        },
    )

    assert response.status_code == 200
    results = response.json()["results"]
    all_text = " ".join(item["memory_text"].lower() for item in results)

    assert "beta project prefers vector search" not in all_text

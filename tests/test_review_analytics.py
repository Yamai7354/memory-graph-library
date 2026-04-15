def test_review_analytics_endpoint_returns_counts(client):
    namespace = "test_suite_gamma"
    project_id = "project_review_analytics"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_ra_001",
            "episode_id": "episode_ra_001",
            "summary": "Review analytics episode",
            "messages": [
                {"role": "user", "content": "Never auto-promote this."},
                {"role": "assistant", "content": "This should likely go to review."}
            ]
        }
    )

    client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "episode_id": "episode_ra_001",
            "semantic_threshold": 0.99,
            "core_threshold": 0.99
        }
    )

    analytics = client.get(f"/analytics/reviews?namespace={namespace}")
    assert analytics.status_code == 200
    data = analytics.json()
    assert "pending_count" in data
    assert "status_counts" in data
    assert "age_buckets" in data

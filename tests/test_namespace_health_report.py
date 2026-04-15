def test_namespace_health_report_exists(client):
    namespace = "test_suite_gamma"
    project_id = "project_health"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_health_001",
            "episode_id": "episode_health_001",
            "summary": "Namespace health test episode",
            "importance": 0.8,
            "recency_score": 0.9,
            "relevance_score": 0.8,
            "confidence_score": 0.8,
            "messages": [
                {"role": "user", "content": "Health report test."},
                {"role": "assistant", "content": "We should snapshot namespace health."}
            ]
        }
    )

    run_resp = client.post(
        "/maintenance/run",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "dry_run": False,
            "resolve_duplicates": False,
            "apply_retention": False,
            "snapshot_health": True
        }
    )
    assert run_resp.status_code == 200
    assert run_resp.json()["health_snapshot"]["namespace"] == namespace

    health_resp = client.get(f"/maintenance/health?namespace={namespace}")
    assert health_resp.status_code == 200

    data = health_resp.json()
    assert "node_count" in data
    assert "stale_count" in data
    assert "duplicate_group_count" in data
    assert "pending_review_count" in data
    assert "indexes" in data

def test_policy_override_changes_pipeline_behavior(client):
    namespace = "test_suite"
    project_id = "project_test_suite"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    policy_resp = client.post(
        "/policies",
        json={
            "namespace": namespace,
            "id": "policy_strict",
            "scope_level": "project",
            "project_id": project_id,
            "name": "Strict Policy",
            "semantic_threshold": 0.95,
            "core_threshold": 0.97,
            "auto_approve_high_confidence": True,
            "require_human_review_for_core": True,
            "enable_auto_apply": True
        }
    )
    assert policy_resp.status_code == 200

    ingest_resp = client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_policy_001",
            "episode_id": "episode_policy_001",
            "summary": "User prefers reusable modules",
            "importance": 0.5,
            "recency_score": 0.8,
            "relevance_score": 0.8,
            "confidence_score": 0.8,
            "messages": [
                {"role": "user", "content": "I prefer reusable modules."},
                {"role": "assistant", "content": "We should avoid monoliths."}
            ]
        }
    )
    assert ingest_resp.status_code == 200

    pipe_resp = client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "episode_id": "episode_policy_001",
            "reflect_first": True
        }
    )
    assert pipe_resp.status_code == 200
    data = pipe_resp.json()
    assert data["needs_review_count"] >= 1

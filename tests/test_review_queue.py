def test_review_approval_promotes_candidate(client):
    namespace = "test_suite_beta"
    project_id = "project_review"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})
    client.post(
        "/policies",
        json={
            "namespace": namespace,
            "id": "policy_review_heavy",
            "scope_level": "project",
            "project_id": project_id,
            "name": "Review Heavy Policy",
            "semantic_threshold": 0.99,
            "core_threshold": 0.99,
            "auto_approve_high_confidence": True,
            "require_human_review_for_core": True,
            "enable_auto_apply": True
        }
    )

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_review_001",
            "episode_id": "episode_review_001",
            "summary": "User prefers graph modules for review testing",
            "importance": 0.4,
            "recency_score": 0.7,
            "relevance_score": 0.8,
            "confidence_score": 0.8,
            "messages": [
                {"role": "user", "content": "I prefer graph modules for review testing."},
                {"role": "assistant", "content": "We should avoid accidental auto-promotion."}
            ]
        }
    )

    pipeline_resp = client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "episode_id": "episode_review_001"
        }
    )
    assert pipeline_resp.status_code == 200
    assert pipeline_resp.json()["needs_review_count"] >= 1

    reviews_resp = client.get("/reviews", params={"namespace": namespace, "status": "pending"})
    assert reviews_resp.status_code == 200
    reviews = reviews_resp.json()
    assert reviews

    review_item_id = reviews[0]["id"]

    decision_resp = client.post(
        "/reviews/decision",
        json={
            "namespace": namespace,
            "review_item_id": review_item_id,
            "decision": "approved",
            "decided_by": "tester",
            "notes": "Looks useful"
        }
    )
    assert decision_resp.status_code == 200

    retrieve_resp = client.get(
        "/retrieve",
        params={
            "namespace": namespace,
            "project_id": project_id,
            "query_text": "graph modules review testing",
            "limit": 10
        }
    )
    assert retrieve_resp.status_code == 200
    texts = " ".join(item["memory_text"].lower() for item in retrieve_resp.json()["results"])
    assert "graph modules" in texts

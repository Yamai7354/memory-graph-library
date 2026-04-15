def test_retrieval_returns_trace_and_explain_endpoint(client):
    namespace = "test_suite"
    project_id = "project_trace"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_trace_001",
            "episode_id": "episode_trace_001",
            "summary": "User prefers reusable graph modules for trace testing",
            "messages": [
                {"role": "user", "content": "I prefer reusable graph modules."},
                {"role": "assistant", "content": "We should keep traceable retrieval."}
            ]
        }
    )

    client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "episode_id": "episode_trace_001",
            "semantic_threshold": 0.75,
            "core_threshold": 0.80
        }
    )

    retrieve = client.get(
        "/retrieve",
        params={
            "namespace": namespace,
            "project_id": project_id,
            "query_text": "reusable graph modules",
            "limit": 10
        }
    )
    assert retrieve.status_code == 200
    payload = retrieve.json()
    assert payload["trace_id"] is not None
    assert payload["results"]

    explain = client.get(
        f"/explain/retrieval/{payload['trace_id']}",
        params={"namespace": namespace}
    )
    assert explain.status_code == 200
    trace = explain.json()
    assert trace["query_text"] == "reusable graph modules"
    assert len(trace["items"]) >= 1

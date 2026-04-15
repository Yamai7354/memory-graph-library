from src.db import neo4j_client


def test_retention_exempt_nodes_survive(client):
    namespace = "test_suite_gamma"
    project_id = "project_retention_exempt"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_keep_001",
            "episode_id": "episode_keep_001",
            "summary": "Retention exemption test",
            "messages": [
                {"role": "user", "content": "Keep this memory."},
                {"role": "assistant", "content": "We should preserve this one."}
            ]
        }
    )

    exempt = client.post(
        "/retention/exempt",
        json={
            "namespace": namespace,
            "node_id": "episode_keep_001",
            "reason": "Pinned test memory",
            "project_id": project_id
        }
    )
    assert exempt.status_code == 200

    neo4j_client.execute_query(
        """
        MATCH (e:Episode {namespace: $namespace, id: "episode_keep_001"})
        SET e.timestamp = datetime() - duration({days: 120})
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
            "snapshot_health": False
        }
    )
    assert run_resp.status_code == 200

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (e:Episode {namespace: $namespace, id: "episode_keep_001"})
        RETURN coalesce(e.archived, false) AS archived, coalesce(e.retention_exempt, false) AS retention_exempt
        """,
        namespace=namespace,
    )

    assert records[0]["retention_exempt"] is True
    assert records[0]["archived"] is False

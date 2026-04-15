from src.bundle_service import export_bundle, import_bundle
from src.db import neo4j_client


def test_bundle_roundtrip(client):
    namespace = "test_suite"
    project_id = "project_bundle"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_bundle_001",
            "episode_id": "episode_bundle_001",
            "summary": "Bundle export import test",
            "messages": [
                {"role": "user", "content": "I prefer reusable graph modules."},
                {"role": "assistant", "content": "We should export and import this safely."}
            ]
        }
    )

    bundle = export_bundle(namespace=namespace, project_id=project_id)
    assert bundle["nodes"]

    neo4j_client.execute_query(
        """
        MATCH (n {namespace: $namespace})
        DETACH DELETE n
        """,
        namespace=namespace,
    )

    result = import_bundle(bundle)
    assert result["imported_nodes"] >= 1

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n {namespace: $namespace})
        RETURN count(*) AS c
        """,
        namespace=namespace,
    )
    assert records[0]["c"] >= 1

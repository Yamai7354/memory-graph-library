from pathlib import Path

from src.bundle_service import export_bundle, read_bundle_file, write_bundle_file


def test_bundle_can_be_written_and_read(client, tmp_path: Path):
    namespace = "test_suite_beta"
    project_id = "project_cli_bundle"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_cli_bundle_001",
            "episode_id": "episode_cli_bundle_001",
            "summary": "CLI bundle flow test",
            "messages": [
                {"role": "user", "content": "Export me later."},
                {"role": "assistant", "content": "A bundle file should work."}
            ]
        }
    )

    bundle = export_bundle(namespace=namespace, project_id=project_id)
    out = tmp_path / "bundle.json"
    write_bundle_file(bundle, out)

    loaded = read_bundle_file(out)
    assert loaded["meta"]["namespace"] == namespace
    assert loaded["nodes"]

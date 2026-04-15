def test_automation_history_records_manual_run(client):
    namespace = "test_suite"
    project_id = "project_auto_hist"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    upsert = client.post(
        "/automation/jobs",
        json={
            "namespace": namespace,
            "id": "job_history_test",
            "name": "History Test",
            "job_type": "maintenance",
            "trigger_type": "interval",
            "enabled": True,
            "project_id": project_id,
            "interval_minutes": 60,
            "resolve_duplicates": False,
            "apply_retention": False,
            "snapshot_health": False,
            "dry_run": True
        }
    )
    assert upsert.status_code == 200

    run_now = client.post(f"/automation/jobs/run/job_history_test?namespace={namespace}")
    assert run_now.status_code == 200
    assert "history_id" in run_now.json()

    history = client.get(f"/automation/history?namespace={namespace}")
    assert history.status_code == 200
    assert any(item["job_id"] == "job_history_test" for item in history.json())

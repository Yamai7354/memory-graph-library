def test_upsert_and_run_automation_job(client):
    namespace = "test_suite"
    project_id = "project_auto"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    upsert = client.post(
        "/automation/jobs",
        json={
            "namespace": namespace,
            "id": "job_test_review_sla",
            "name": "Test Review SLA",
            "job_type": "review_sla",
            "trigger_type": "interval",
            "enabled": True,
            "project_id": project_id,
            "interval_minutes": 60,
            "sla_hours": 1
        }
    )
    assert upsert.status_code == 200

    jobs = client.get(f"/automation/jobs?namespace={namespace}")
    assert jobs.status_code == 200
    assert any(j["id"] == "job_test_review_sla" for j in jobs.json())

    run_now = client.post(f"/automation/jobs/run/job_test_review_sla?namespace={namespace}")
    assert run_now.status_code == 200
    assert "alerts_created" in run_now.json()

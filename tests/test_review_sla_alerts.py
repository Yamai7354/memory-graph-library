from src.db import neo4j_client


def test_review_sla_alert_creation(client):
    namespace = "test_suite_beta"
    project_id = "project_alerts"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/ingest/chat",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "session_id": "session_review_alert_001",
            "episode_id": "episode_review_alert_001",
            "summary": "Review SLA test episode",
            "messages": [
                {"role": "user", "content": "This should go to review."},
                {"role": "assistant", "content": "Never auto-promote this core item."}
            ]
        }
    )

    client.post(
        "/pipeline/episode",
        json={
            "namespace": namespace,
            "project_id": project_id,
            "episode_id": "episode_review_alert_001",
            "semantic_threshold": 0.99,
            "core_threshold": 0.99
        }
    )

    neo4j_client.execute_query(
        """
        MATCH (r:ReviewItem {namespace: $namespace})
        SET r.created_at = datetime() - duration({hours: 30})
        """,
        namespace=namespace,
    )

    client.post(
        "/automation/jobs",
        json={
            "namespace": namespace,
            "id": "job_review_sla_manual",
            "name": "Manual SLA",
            "job_type": "review_sla",
            "trigger_type": "interval",
            "enabled": True,
            "project_id": project_id,
            "interval_minutes": 60,
            "sla_hours": 24
        }
    )

    run_now = client.post(f"/automation/jobs/run/job_review_sla_manual?namespace={namespace}")
    assert run_now.status_code == 200
    assert run_now.json()["alerts_created"] >= 1

    alerts = client.get(f"/alerts?namespace={namespace}&status=open")
    assert alerts.status_code == 200
    assert len(alerts.json()) >= 1

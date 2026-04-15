from src.db import neo4j_client


def test_alert_dedupe_and_escalation(client):
    namespace = "test_suite_beta"
    project_id = "project_alert_dedupe"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    client.post(
        "/alerts/policies",
        json={
            "namespace": namespace,
            "id": "policy_alert_test",
            "project_id": project_id,
            "alert_type": "review_sla",
            "name": "Alert Test Policy",
            "dedupe_window_minutes": 120,
            "escalate_after_hours": 1,
            "escalate_severity": "critical"
        }
    )

    client.post(
        "/automation/jobs",
        json={
            "namespace": namespace,
            "id": "job_alert_escalation_test",
            "name": "Alert Escalation Test",
            "job_type": "alert_escalation",
            "trigger_type": "interval",
            "enabled": True,
            "project_id": project_id,
            "interval_minutes": 60
        }
    )

    neo4j_client.execute_query(
        """
        MERGE (a:AlertEvent {namespace: $namespace, id: "alert_manual_001"})
        SET a.project_id = $project_id,
            a.alert_type = "review_sla",
            a.severity = "warning",
            a.title = "Manual alert",
            a.detail = "Manual test alert",
            a.status = "open",
            a.fingerprint = "manual_alert_fingerprint",
            a.created_at = datetime() - duration({hours: 2})
        """,
        namespace=namespace,
        project_id=project_id,
    )

    escalate = client.post(f"/automation/jobs/run/job_alert_escalation_test?namespace={namespace}")
    assert escalate.status_code == 200
    assert escalate.json()["escalated_count"] >= 1

    alerts = client.get(f"/alerts?namespace={namespace}&status=open")
    assert alerts.status_code == 200
    severities = [a["severity"] for a in alerts.json()]
    assert "critical" in severities

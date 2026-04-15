def test_metrics_and_dashboard_render(client):
    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    data = metrics_resp.json()
    assert "node_count" in data
    assert "relationship_count" in data
    assert "indexes" in data

    dashboard_resp = client.get("/dashboard")
    assert dashboard_resp.status_code == 200
    assert "Memory Graph Library Dashboard" in dashboard_resp.text

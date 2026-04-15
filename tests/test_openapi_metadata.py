def test_openapi_has_tags_and_metadata(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200

    data = response.json()
    assert data["info"]["title"] == "Memory Graph Library API"
    assert data["info"]["version"] == "1.0.0"

    tags = {tag["name"] for tag in data.get("tags", [])}
    assert "system" in tags
    assert "memory" in tags
    assert "maintenance" in tags
    assert "bundles" in tags

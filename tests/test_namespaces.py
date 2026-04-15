def test_create_and_list_namespace(client):
    response = client.post(
        "/namespaces",
        json={
            "id": "test_suite",
            "kind": "project",
            "description": "Test namespace",
            "parent_id": "global",
        },
    )
    assert response.status_code == 200
    assert response.json()["namespace"] == "test_suite"

    listing = client.get("/namespaces")
    assert listing.status_code == 200

    ids = [item["id"] for item in listing.json()]
    assert "test_suite" in ids

from src.db import neo4j_client


def test_duplicate_merge_job_soft_archives_duplicates(client):
    namespace = "test_suite_beta"
    project_id = "project_duplicates"

    client.post("/namespaces", json={"id": namespace, "kind": "project", "parent_id": "global"})

    neo4j_client.execute_query(
        """
        MERGE (a:Fact {namespace: $namespace, id: "fact_dup_a"})
        SET a.content = "Reusable graph modules are good for future projects.",
            a.summary = a.content,
            a.project_id = $project_id,
            a.importance = 0.8,
            a.confidence_score = 0.9

        MERGE (b:Fact {namespace: $namespace, id: "fact_dup_b"})
        SET b.content = "Reusable graph modules are good for future projects.",
            b.summary = b.content,
            b.project_id = $project_id,
            b.importance = 0.7,
            b.confidence_score = 0.8
        """,
        namespace=namespace,
        project_id=project_id,
    )

    find_resp = client.post(
        f"/maintenance/duplicates/find?namespace={namespace}&project_id={project_id}"
    )
    assert find_resp.status_code == 200
    data = find_resp.json()
    assert data["group_count"] >= 1

    group_id = data["groups"][0]["group_id"]

    merge_resp = client.post(
        "/maintenance/duplicates/merge",
        json={
            "namespace": namespace,
            "group_id": group_id,
            "mode": "soft"
        }
    )
    assert merge_resp.status_code == 200
    assert merge_resp.json()["resolved_count"] >= 1

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n:Fact {namespace: $namespace})
        RETURN n.id AS id, coalesce(n.archived, false) AS archived
        ORDER BY n.id
        """,
        namespace=namespace,
    )

    archived_count = sum(1 for r in records if r["archived"])
    assert archived_count >= 1

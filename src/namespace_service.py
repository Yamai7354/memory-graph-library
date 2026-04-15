from __future__ import annotations

from typing import Any, Dict, List, Optional
from src.db import neo4j_client


def ensure_namespace(
    namespace_id: str,
    kind: str = "project",
    description: Optional[str] = None,
    parent_id: Optional[str] = "global",
) -> None:
    with neo4j_client.session() as session:
        session.run(
            """
            MERGE (ns:Namespace {id: $namespace_id})
            ON CREATE SET ns.kind = $kind
            SET ns.description = coalesce($description, ns.description, "")

            WITH ns
            OPTIONAL MATCH (parent:Namespace {id: $parent_id})
            FOREACH (_ IN CASE WHEN parent IS NULL OR $parent_id IS NULL THEN [] ELSE [1] END |
                MERGE (ns)-[:INHERITS_FROM]->(parent)
            )
            """,
            namespace_id=namespace_id,
            kind=kind,
            description=description,
            parent_id=parent_id,
        ).consume()


def ensure_project(namespace_id: str, project_id: str, project_name: Optional[str] = None) -> None:
    with neo4j_client.session() as session:
        session.run(
            """
            MERGE (ns:Namespace {id: $namespace_id})
            ON CREATE SET ns.kind = "project"

            MERGE (p:Project {namespace: $namespace_id, id: $project_id})
            ON CREATE SET p.name = coalesce($project_name, $project_id),
                          p.status = "active",
                          p.project_id = $project_id

            MERGE (ns)-[:OWNS_PROJECT]->(p)
            """,
            namespace_id=namespace_id,
            project_id=project_id,
            project_name=project_name,
        ).consume()


def list_namespaces() -> List[Dict[str, Any]]:
    with neo4j_client.session() as session:
        result = session.run(
            """
            MATCH (ns:Namespace)
            OPTIONAL MATCH (ns)-[:INHERITS_FROM]->(parent:Namespace)
            RETURN ns.id AS id, ns.kind AS kind, ns.description AS description, parent.id AS parent_id
            ORDER BY ns.id
            """
        )
        return [dict(row) for row in result]

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.db import neo4j_client


SAFE_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_name(name: str) -> str:
    if not SAFE_NAME_RE.match(name):
        raise ValueError(f"Unsafe label/type name: {name}")
    return name


def export_bundle(namespace: str, project_id: Optional[str] = None) -> Dict[str, Any]:
    node_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (n)
        WHERE n.namespace = $namespace
          AND (
            $project_id IS NULL
            OR n.project_id IS NULL
            OR n.project_id = "global"
            OR n.project_id = $project_id
          )
        RETURN labels(n) AS labels, properties(n) AS props
        ORDER BY n.id
        """,
        namespace=namespace,
        project_id=project_id,
    )

    rel_records, _, _ = neo4j_client.execute_query(
        """
        MATCH (a)-[r]->(b)
        WHERE a.namespace = $namespace
          AND b.namespace = $namespace
          AND (
            $project_id IS NULL
            OR a.project_id IS NULL
            OR a.project_id = "global"
            OR a.project_id = $project_id
          )
          AND (
            $project_id IS NULL
            OR b.project_id IS NULL
            OR b.project_id = "global"
            OR b.project_id = $project_id
          )
        RETURN type(r) AS type,
               properties(r) AS props,
               a.namespace AS start_namespace,
               a.id AS start_id,
               b.namespace AS end_namespace,
               b.id AS end_id
        """,
        namespace=namespace,
        project_id=project_id,
    )

    return {
        "meta": {
            "namespace": namespace,
            "project_id": project_id,
            "format_version": "1.0",
        },
        "nodes": [dict(r) for r in node_records],
        "relationships": [dict(r) for r in rel_records],
    }


def import_bundle(bundle: Dict[str, Any]) -> Dict[str, Any]:
    imported_nodes = 0
    imported_relationships = 0

    with neo4j_client.session() as session:
        for node in bundle.get("nodes", []):
            labels = node["labels"]
            props = dict(node["props"])
            namespace = props.get("namespace")
            node_id = props.get("id")

            if not namespace or not node_id:
                raise ValueError("Bundle node is missing namespace or id")

            # Use APOC to safely handle dynamic labels
            query = """
            CALL apoc.merge.node($labels, {namespace: $namespace, id: $node_id}, $props, $props)
            YIELD node
            RETURN count(node) AS c
            """
            session.run(
                query,
                labels=labels,
                namespace=namespace,
                node_id=node_id,
                props=props,
            ).consume()
            imported_nodes += 1

        for rel in bundle.get("relationships", []):
            rel_type = rel["type"]
            start_namespace = rel["start_namespace"]
            start_id = rel["start_id"]
            end_namespace = rel["end_namespace"]
            end_id = rel["end_id"]
            props = dict(rel["props"])

            # Use APOC to safely handle dynamic relationship types
            query = """
            MATCH (a {namespace: $start_namespace, id: $start_id})
            MATCH (b {namespace: $end_namespace, id: $end_id})
            CALL apoc.merge.relationship(a, $rel_type, {}, $props, b, $props)
            YIELD rel
            RETURN count(rel) AS c
            """
            session.run(
                query,
                start_namespace=start_namespace,
                start_id=start_id,
                end_namespace=end_namespace,
                end_id=end_id,
                rel_type=rel_type,
                props=props,
            ).consume()
            imported_relationships += 1

    return {
        "imported_nodes": imported_nodes,
        "imported_relationships": imported_relationships,
    }


def write_bundle_file(bundle: Dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(bundle, indent=2, default=str), encoding="utf-8")


def read_bundle_file(input_path: Path) -> Dict[str, Any]:
    return json.loads(input_path.read_text(encoding="utf-8"))

"""Test that the import pipeline is idempotent.

Running the import twice must not create duplicate nodes or relationships.
"""

import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _count_nodes_and_rels(session):
    """Return (node_count, rel_count) for the entire graph."""
    result = session.run("MATCH (n) RETURN count(n) AS nodes")
    nodes = result.single()["nodes"]
    result = session.run("MATCH ()-[r]->() RETURN count(r) AS rels")
    rels = result.single()["rels"]
    return nodes, rels


def _count_by_label(session, label):
    """Return count of nodes with a given label."""
    result = session.run(f"MATCH (n:{label}) RETURN count(n) AS cnt")
    return result.single()["cnt"]


def _run_import(session):
    """Execute the import.cypher statements against the session."""
    import_path = PROJECT_ROOT / "src" / "etl" / "import.cypher"
    cypher = import_path.read_text()

    # Split on blank-line-separated statements (each starts after a comment block)
    statements = []
    current = []
    for line in cypher.splitlines():
        stripped = line.strip()
        if stripped.startswith("//") or stripped == "":
            if current:
                statements.append("\n".join(current))
                current = []
        else:
            current.append(line)
    if current:
        statements.append("\n".join(current))

    for stmt in statements:
        stmt = stmt.strip()
        if stmt:
            session.run(stmt)


@pytest.mark.integration
class TestImportIdempotent:
    """Verify that running import twice produces the same graph."""

    def test_double_import_same_counts(self, neo4j_driver, clean_db):
        """Import sample data twice; node/rel counts must be identical."""
        # First, generate CSVs
        subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "src" / "etl" / "jsonl_to_csv.py"),
             str(PROJECT_ROOT / "sample_data" / "logs.jsonl"),
             str(PROJECT_ROOT / "build")],
            check=True,
        )

        with neo4j_driver.session() as session:
            # First import
            _run_import(session)
            first_nodes, first_rels = _count_nodes_and_rels(session)

            # Verify we actually loaded something
            assert first_nodes > 0, "Import should produce nodes"
            assert first_rels > 0, "Import should produce relationships"

            # Second import (idempotent)
            _run_import(session)
            second_nodes, second_rels = _count_nodes_and_rels(session)

            assert first_nodes == second_nodes, (
                f"Node count changed: {first_nodes} → {second_nodes}"
            )
            assert first_rels == second_rels, (
                f"Rel count changed: {first_rels} → {second_rels}"
            )

    def test_expected_node_counts(self, neo4j_driver, clean_db):
        """After import, verify expected node label counts."""
        subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "src" / "etl" / "jsonl_to_csv.py"),
             str(PROJECT_ROOT / "sample_data" / "logs.jsonl"),
             str(PROJECT_ROOT / "build")],
            check=True,
        )

        with neo4j_driver.session() as session:
            _run_import(session)

            agents = _count_by_label(session, "Agent")
            events = _count_by_label(session, "SourceEvent")
            memories = _count_by_label(session, "Memory")
            concepts = _count_by_label(session, "Concept")

            assert agents == 3, f"Expected 3 agents, got {agents}"
            assert events == 20, f"Expected 20 events, got {events}"
            assert memories == 28, f"Expected 28 memories, got {memories}"
            assert concepts > 0, "Should have at least 1 concept"

"""Smoke tests for the query library.

Requires Neo4j to be running. Tests load their own data.
"""

import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _run_cypher_file(session, filename: str):
    """Execute a cypher file's statements against the session."""
    filepath = PROJECT_ROOT / "src" / "graph" / filename
    if not filepath.exists():
        filepath = PROJECT_ROOT / "src" / "etl" / filename
        
    cypher = filepath.read_text()
    statements = []
    current: list[str] = []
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

def _run_import(session):
    """Execute the schema and import cypher statements."""
    _run_cypher_file(session, "constraints.cypher")
    _run_cypher_file(session, "indexes.cypher")
    _run_cypher_file(session, "import.cypher")


@pytest.fixture(scope="class")
def loaded_graph(neo4j_driver):
    """Ensure sample data is loaded before smoke tests run."""
    # Generate CSVs
    subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "src" / "etl" / "jsonl_to_csv.py"),
         str(PROJECT_ROOT / "sample_data" / "logs.jsonl"),
         str(PROJECT_ROOT / "build")],
        check=True,
    )
    # Wipe and reload
    with neo4j_driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
        _run_import(session)
        result = session.run("MATCH (n) RETURN count(n) AS cnt")
        assert result.single()["cnt"] > 0, "Graph should have data after import"
    yield
    # No cleanup — leave data for inspection


@pytest.mark.integration
@pytest.mark.usefixtures("loaded_graph")
class TestQuerySmoke:
    """Run each core query and verify non-empty results."""

    def test_fulltext_relevance(self, neo4j_driver):
        """Fulltext search returns results for a known term."""
        with neo4j_driver.session() as session:
            result = session.run(
                """
                CALL db.index.fulltext.queryNodes("memoryTextIndex", $q)
                YIELD node, score
                MATCH (node)-[:FOR_AGENT]->(a:Agent {agent_id: $agent_id})
                RETURN node.memory_id AS memory_id, node.canonical_text AS text, score
                ORDER BY score DESC
                LIMIT 10
                """,
                q="ETL pipeline",
                agent_id="critic-beta",
            )
            records = list(result)
            assert len(records) > 0, "Fulltext should find 'ETL pipeline' matches"

    def test_timeline_query(self, neo4j_driver):
        """Timeline query returns memories in a time range."""
        with neo4j_driver.session() as session:
            result = session.run(
                """
                MATCH (m:Memory)-[:FOR_AGENT]->(:Agent {agent_id: $agent_id})
                WHERE m.ts >= datetime($start)
                  AND m.ts <= datetime($end)
                RETURN m.memory_id AS memory_id, m.ts AS ts, m.canonical_text AS text
                ORDER BY m.ts ASC
                LIMIT 50
                """,
                agent_id="planner-alpha",
                start="2026-03-20T00:00:00Z",
                end="2026-03-21T23:59:59Z",
            )
            records = list(result)
            assert len(records) > 0, "Should find planner-alpha memories on 2026-03-20/21"

    def test_concept_pivot(self, neo4j_driver):
        """Concept pivot returns memories mentioning a known concept."""
        with neo4j_driver.session() as session:
            result = session.run(
                """
                MATCH (c:Concept)
                WHERE c.name CONTAINS 'neo4j'
                   OR c.concept_id CONTAINS 'neo4j'
                MATCH (m:Memory)-[:MENTIONS]->(c)
                RETURN m.memory_id AS memory_id, m.canonical_text AS text, c.name AS concept
                LIMIT 20
                """,
            )
            records = list(result)
            assert len(records) > 0, "Should find memories mentioning neo4j"

    def test_agent_day_subgraph(self, neo4j_driver):
        """Admin subgraph query returns data for an agent on a given day."""
        with neo4j_driver.session() as session:
            result = session.run(
                """
                MATCH (a:Agent {agent_id: $agent_id})<-[:FOR_AGENT]-(m:Memory)
                WHERE m.ts >= datetime($date + "T00:00:00Z")
                  AND m.ts <  datetime($date + "T00:00:00Z") + duration("P1D")
                RETURN a.agent_id AS agent_id, m.memory_id AS memory_id, m.ts AS ts
                ORDER BY m.ts ASC
                """,
                agent_id="worker-gamma",
                date="2026-03-20",
            )
            records = list(result)
            assert len(records) > 0, "Should find worker-gamma memories on 2026-03-20"

    def test_graph_statistics(self, neo4j_driver):
        """Graph should have nodes of all expected labels."""
        with neo4j_driver.session() as session:
            result = session.run(
                "CALL db.labels() YIELD label RETURN collect(label) AS labels"
            )
            labels = result.single()["labels"]
            for expected in ["Agent", "SourceEvent", "Memory", "Concept"]:
                assert expected in labels, f"Missing label: {expected}"

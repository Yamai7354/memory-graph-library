#!/usr/bin/env python3
"""
demo.py — End-to-end demo: parse JSONL → import into Neo4j → run 5 core queries.

Usage:
    python src/demo/demo.py [--neo4j-uri bolt://localhost:7687]
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

from neo4j import GraphDatabase

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def wait_for_neo4j(driver, timeout=60):
    """Wait until Neo4j is ready."""
    print("⏳ Waiting for Neo4j...")
    start = time.time()
    while time.time() - start < timeout:
        try:
            driver.verify_connectivity()
            print("✅ Neo4j is ready")
            return
        except Exception:
            time.sleep(2)
    raise RuntimeError(f"Neo4j not ready after {timeout}s")


def run_cypher_file(session, path: Path):
    """Execute a .cypher file statement by statement."""
    cypher = path.read_text()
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


def step(num: int, title: str):
    """Print a numbered step header."""
    print(f"\n{'='*60}")
    print(f"  Step {num}: {title}")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="Memory Graph Demo")
    parser.add_argument("--neo4j-uri", default="bolt://localhost:7687")
    parser.add_argument("--neo4j-user", default="neo4j")
    parser.add_argument("--neo4j-password", default="neo4j")
    args = parser.parse_args()

    driver = GraphDatabase.driver(
        args.neo4j_uri, auth=(args.neo4j_user, args.neo4j_password)
    )
    wait_for_neo4j(driver)

    # ── Step 1: Normalize JSONL → CSV ──────────────────────────
    step(1, "Normalize JSONL → CSV")
    build_dir = PROJECT_ROOT / "build"
    build_dir.mkdir(exist_ok=True)
    subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "src" / "etl" / "jsonl_to_csv.py"),
         str(PROJECT_ROOT / "sample_data" / "logs.jsonl"),
         str(build_dir)],
        check=True,
    )

    # ── Step 2: Apply constraints + indexes ────────────────────
    step(2, "Apply constraints and indexes")
    with driver.session() as session:
        for f in ["constraints.cypher", "indexes.cypher"]:
            path = PROJECT_ROOT / "src" / "graph" / f
            print(f"  Running {f}...")
            run_cypher_file(session, path)
    print("  ✅ Constraints and indexes applied")

    # ── Step 3: Import graph data ──────────────────────────────
    step(3, "Import graph data from CSVs")
    with driver.session() as session:
        run_cypher_file(session, PROJECT_ROOT / "src" / "etl" / "import.cypher")

        # Print counts
        for label in ["Agent", "SourceEvent", "Memory", "Concept"]:
            result = session.run(f"MATCH (n:{label}) RETURN count(n) AS cnt")
            cnt = result.single()["cnt"]
            print(f"  {label}: {cnt} nodes")

        result = session.run("MATCH ()-[r]->() RETURN count(r) AS cnt")
        print(f"  Relationships: {result.single()['cnt']} total")

    # ── Step 4: Run core queries ───────────────────────────────
    step(4, "Running 5 core queries")

    with driver.session() as session:
        # Query 1: Fulltext relevance
        print("\n📌 Query 1: Fulltext relevance — search 'ETL pipeline'")
        print("-" * 50)
        result = session.run(
            """
            CALL db.index.fulltext.queryNodes("memoryTextIndex", $q)
            YIELD node, score
            MATCH (node)-[:FOR_AGENT]->(a:Agent)
            RETURN node.memory_id AS id, a.agent_id AS agent,
                   node.kind AS kind, score,
                   left(node.text, 80) AS text
            ORDER BY score DESC LIMIT 5
            """,
            q="ETL pipeline import",
        )
        for r in result:
            print(f"  [{r['kind']}] {r['agent']}: {r['text']}… (score: {r['score']:.3f})")

        # Query 2: Concept pivot
        print("\n📌 Query 2: Concept pivot — 'neo4j'")
        print("-" * 50)
        result = session.run(
            """
            MATCH (c:Concept)
            WHERE c.concept_id = 'neo4j'
            MATCH (m:Memory)-[:MENTIONS]->(c)
            OPTIONAL MATCH (m)-[:FOR_AGENT]->(a:Agent)
            RETURN m.memory_id AS id, a.agent_id AS agent,
                   m.kind AS kind, left(m.text, 80) AS text
            ORDER BY m.ts DESC LIMIT 5
            """,
        )
        for r in result:
            print(f"  [{r['kind']}] {r['agent']}: {r['text']}…")

        # Query 3: Timeline
        print("\n📌 Query 3: Timeline — planner-alpha on 2026-03-20")
        print("-" * 50)
        result = session.run(
            """
            MATCH (m:Memory)-[:FOR_AGENT]->(:Agent {agent_id: $agent_id})
            WHERE m.ts >= datetime($start) AND m.ts <= datetime($end)
            RETURN m.ts AS ts, m.kind AS kind, left(m.text, 80) AS text
            ORDER BY m.ts ASC LIMIT 10
            """,
            agent_id="planner-alpha",
            start="2026-03-20T00:00:00Z",
            end="2026-03-20T23:59:59Z",
        )
        for r in result:
            print(f"  {r['ts']} [{r['kind']}] {r['text']}…")

        # Query 4: Agent subgraph stats
        print("\n📌 Query 4: Agent subgraph — worker-gamma day view")
        print("-" * 50)
        result = session.run(
            """
            MATCH (a:Agent {agent_id: $agent_id})<-[:FOR_AGENT]-(m:Memory)
            WHERE m.ts >= datetime($date + "T00:00:00Z")
              AND m.ts <  datetime($date + "T00:00:00Z") + duration("P1D")
            OPTIONAL MATCH (m)-[:MENTIONS]->(c:Concept)
            RETURN m.memory_id AS id, m.kind AS kind,
                   left(m.text, 60) AS text,
                   collect(c.name) AS concepts,
                   m.ts AS ts
            ORDER BY ts ASC
            """,
            agent_id="worker-gamma",
            date="2026-03-20",
        )
        for r in result:
            concepts = ", ".join(r["concepts"]) if r["concepts"] else "—"
            print(f"  [{r['kind']}] {r['text']}…  concepts: {concepts}")

        # Query 5: Graph statistics
        print("\n📌 Query 5: Graph statistics")
        print("-" * 50)
        for label in ["Agent", "SourceEvent", "Memory", "Concept"]:
            result = session.run(f"MATCH (n:{label}) RETURN count(n) AS cnt")
            print(f"  {label}: {result.single()['cnt']}")
        result = session.run(
            "MATCH ()-[r]->() RETURN type(r) AS t, count(r) AS cnt ORDER BY cnt DESC"
        )
        for r in result:
            print(f"  {r['t']}: {r['cnt']} relationships")

    # ── Step 5: Summary ────────────────────────────────────────
    step(5, "Demo complete ✅")
    print("  Graph is ready at http://localhost:7474")
    print("  Run: CALL db.schema.visualization() in Neo4j Browser for visual schema")

    driver.close()


if __name__ == "__main__":
    main()

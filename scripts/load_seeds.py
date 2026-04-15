from __future__ import annotations

from src.db import neo4j_client


SEED_QUERIES = [
    """
    MERGE (u:User {id: "user_randy"})
    SET u.name = "Randy",
        u.created_at = datetime(),
        u.source = "seed"
    """,
    """
    MERGE (p1:Preference {id: "pref_local_first"})
    SET p1.name = "Local-first AI", p1.value = "preferred", p1.importance = 0.9
    MERGE (p2:Preference {id: "pref_graph_memory"})
    SET p2.name = "Graph-based memory", p2.value = "preferred", p2.importance = 0.85
    MERGE (u:User {id: "user_randy"})
    MERGE (u)-[:PREFERS]->(p1)
    MERGE (u)-[:PREFERS]->(p2)
    """,
    """
    MERGE (a:Agent {id: "agent_rikka"})
    SET a.name = "Rikka", a.role = "Coordinator"
    MERGE (mb1:MemoryBlock {id: "mb_persona"})
    SET mb1.block_type = "persona", mb1.content = "Helpful coordinator agent", mb1.importance = 0.95
    MERGE (mb2:MemoryBlock {id: "mb_human"})
    SET mb2.block_type = "human", mb2.content = "User prefers local-first systems and structured planning", mb2.importance = 0.95
    MERGE (a)-[:HAS_PERSONA]->(mb1)
    MERGE (a)-[:HAS_HUMAN_CONTEXT]->(mb2)
    """,
    """
    MERGE (proj:Project {id: "project_memory_graph_library"})
    SET proj.name = "Memory Graph Library", proj.status = "prototype", proj.importance = 0.9
    MERGE (concept1:Concept {id: "concept_semantic_memory"})
    SET concept1.name = "Semantic Memory"
    MERGE (concept2:Concept {id: "concept_episodic_memory"})
    SET concept2.name = "Episodic Memory"
    MERGE (proj)-[:INVOLVES]->(concept1)
    MERGE (proj)-[:INVOLVES]->(concept2)
    """,
]


def main() -> None:
    with neo4j_client.session() as session:
        for query in SEED_QUERIES:
            session.run(query).consume()
            print("Loaded seed query.")
    neo4j_client.close()


if __name__ == "__main__":
    main()

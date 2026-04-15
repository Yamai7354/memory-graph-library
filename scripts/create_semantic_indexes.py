from __future__ import annotations

from src.db import neo4j_client
from src.embedding_service import get_embedding_dimension


EMBEDDING_DIMENSION = get_embedding_dimension()


STATEMENTS = [
    """
    CREATE FULLTEXT INDEX memory_text_ft IF NOT EXISTS
    FOR (n:MemoryBlock|Fact|Rule|Insight|Preference)
    ON EACH [n.content, n.summary, n.name]
    """,
    f"""
    CREATE VECTOR INDEX memoryblock_embedding_idx IF NOT EXISTS
    FOR (n:MemoryBlock) ON (n.embedding)
    OPTIONS {{ indexConfig: {{
      `vector.dimensions`: {EMBEDDING_DIMENSION},
      `vector.similarity_function`: 'cosine'
    }} }}
    """,
    f"""
    CREATE VECTOR INDEX fact_embedding_idx IF NOT EXISTS
    FOR (n:Fact) ON (n.embedding)
    OPTIONS {{ indexConfig: {{
      `vector.dimensions`: {EMBEDDING_DIMENSION},
      `vector.similarity_function`: 'cosine'
    }} }}
    """,
    f"""
    CREATE VECTOR INDEX rule_embedding_idx IF NOT EXISTS
    FOR (n:Rule) ON (n.embedding)
    OPTIONS {{ indexConfig: {{
      `vector.dimensions`: {EMBEDDING_DIMENSION},
      `vector.similarity_function`: 'cosine'
    }} }}
    """,
    f"""
    CREATE VECTOR INDEX insight_embedding_idx IF NOT EXISTS
    FOR (n:Insight) ON (n.embedding)
    OPTIONS {{ indexConfig: {{
      `vector.dimensions`: {EMBEDDING_DIMENSION},
      `vector.similarity_function`: 'cosine'
    }} }}
    """,
    f"""
    CREATE VECTOR INDEX preference_embedding_idx IF NOT EXISTS
    FOR (n:Preference) ON (n.embedding)
    OPTIONS {{ indexConfig: {{
      `vector.dimensions`: {EMBEDDING_DIMENSION},
      `vector.similarity_function`: 'cosine'
    }} }}
    """,
]


def main() -> None:
    neo4j_client.verify_connectivity()
    print(f"[index] using embedding dimension={EMBEDDING_DIMENSION}")
    with neo4j_client.session() as session:
        for stmt in STATEMENTS:
            session.run(stmt).consume()
            print("[index] applied")
    neo4j_client.close()


if __name__ == "__main__":
    main()

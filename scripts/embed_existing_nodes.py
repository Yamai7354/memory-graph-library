from __future__ import annotations

from src.db import neo4j_client
from src.embedding_service import embedding_provider


TARGETS = [
    ("MemoryBlock", "content"),
    ("Fact", "content"),
    ("Rule", "content"),
    ("Insight", "content"),
    ("Preference", "name"),
]


def main() -> None:
    neo4j_client.verify_connectivity()

    with neo4j_client.session() as session:
        for label, text_field in TARGETS:
            rows = session.run(
                f"""
                MATCH (n:{label})
                WHERE n.embedding IS NULL AND n.{text_field} IS NOT NULL
                RETURN n.namespace AS namespace, n.id AS id, n.{text_field} AS text
                """
            )

            for row in rows:
                embedding = embedding_provider.embed_text(row["text"])
                session.run(
                    f"""
                    MATCH (n:{label} {{namespace: $namespace, id: $id}})
                    SET n.embedding = $embedding
                    """,
                    namespace=row["namespace"],
                    id=row["id"],
                    embedding=embedding,
                ).consume()

                print(f"[embed] {label} {row['namespace']}/{row['id']}")

    neo4j_client.close()


if __name__ == "__main__":
    main()

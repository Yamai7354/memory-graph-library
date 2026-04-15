from __future__ import annotations

from src.db import neo4j_client


def main() -> None:
    neo4j_client.verify_connectivity()
    with neo4j_client.session() as session:
        result = session.run("RETURN 1 AS ok").single()
        print(f"[neo4j] bootstrap check: {result['ok']}")
    neo4j_client.close()


if __name__ == "__main__":
    main()

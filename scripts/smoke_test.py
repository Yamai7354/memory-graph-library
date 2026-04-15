from __future__ import annotations

from src.db import neo4j_client


def main() -> None:
    neo4j_client.verify_connectivity()
    with neo4j_client.session() as session:
        count = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
        print(f"[smoke-test] node_count={count}")
    neo4j_client.close()


if __name__ == "__main__":
    main()

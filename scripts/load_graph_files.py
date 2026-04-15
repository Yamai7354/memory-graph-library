from __future__ import annotations

from pathlib import Path
from src.cypher_loader import iter_cypher_files, load_cypher_file
from src.db import neo4j_client

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_DIR = BASE_DIR / "schemas"
SEED_DIR = BASE_DIR / "seeds"


def run_dir(path: Path) -> None:
    with neo4j_client.session() as session:
        for cypher_file in iter_cypher_files(path):
            print(f"[load] {cypher_file.relative_to(BASE_DIR)}")
            statements = load_cypher_file(cypher_file)
            for statement in statements:
                session.run(statement).consume()


def main() -> None:
    neo4j_client.verify_connectivity()
    run_dir(SCHEMA_DIR)
    run_dir(SEED_DIR)
    neo4j_client.close()
    print("[done] graph files loaded")


if __name__ == "__main__":
    main()

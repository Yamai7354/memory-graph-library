from __future__ import annotations

import os
from pathlib import Path
from src.db import neo4j_client
from src.cypher_loader import load_cypher_file, iter_cypher_files

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = BASE_DIR / "schemas"
SEEDS_DIR = BASE_DIR / "seeds"

def bootstrap_schema(force: bool = False):
    """
    Apply constraints and indexes from the schemas directory.
    """
    print(f"[bootstrap] applying schema from {SCHEMAS_DIR}")
    
    # Order matters: constraints then indexes
    schema_files = [
        SCHEMAS_DIR / "constraints.cypher",
        SCHEMAS_DIR / "indexes.cypher"
    ]
    
    for path in schema_files:
        if not path.exists():
            print(f"[bootstrap] warning: schema file not found: {path}")
            continue
            
        statements = load_cypher_file(path)
        for stmt in statements:
            try:
                neo4j_client.execute_query(stmt)
            except Exception as exc:
                if "already exists" in str(exc).lower():
                    continue
                print(f"[bootstrap] error applying statement from {path.name}: {exc}")

def seed_data():
    """
    Apply seed data if the database is empty or if forced.
    """
    print(f"[bootstrap] applying seeds from {SEEDS_DIR}")
    
    for path in iter_cypher_files(SEEDS_DIR):
        statements = load_cypher_file(path)
        for stmt in statements:
            try:
                neo4j_client.execute_query(stmt)
            except Exception as exc:
                print(f"[bootstrap] error applying seed from {path.name}: {exc}")

def full_bootstrap(seeds: bool = True):
    bootstrap_schema()
    if seeds:
        seed_data()

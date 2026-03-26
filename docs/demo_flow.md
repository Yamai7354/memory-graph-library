# Demo Flow

Step-by-step walkthrough for the memory graph prototype demo.

## Prerequisites

- Docker running
- Python 3.10+ with `neo4j` package installed
- Repository cloned

## Steps

### 1. Boot the stack
```bash
make up
```
Starts Neo4j 5.x Community with APOC plugin. Waits until Neo4j is responsive.

### 2. Apply schema
```bash
make schema
```
Creates uniqueness constraints on all node IDs and indexes (composite, fulltext).

### 3. Import sample data
```bash
make import
```
This runs two sub-steps:
1. **Normalize**: `jsonl_to_csv.py` reads `sample_data/logs.jsonl` and produces 5 CSVs
2. **Import**: `import.cypher` MERGE-loads all CSVs into the graph

Expected output:
- 3 Agents
- 20 SourceEvents
- 20 Memories
- 30+ Concepts
- 60+ MENTIONS relationships

### 4. Run the demo
```bash
make demo
```
Executes 5 queries:
1. **Fulltext relevance** — searches for "ETL pipeline" scoped to agents
2. **Concept pivot** — finds all memories mentioning "neo4j"
3. **Timeline** — planner-alpha's memories on 2026-03-20
4. **Agent subgraph** — worker-gamma's day view with concepts
5. **Graph statistics** — node/relationship counts

### 5. Explore in Neo4j Browser
```
open http://localhost:7474
```
Try:
```cypher
CALL db.schema.visualization()
```
to see the visual schema.

### 6. Run tests
```bash
make test
```
- `test_import_idempotent` — verifies double-import produces same counts
- `test_query_smoke` — verifies all queries return results

### 7. Clean up
```bash
make reset   # stops Neo4j + deletes data volumes
make clean   # removes generated CSVs
```

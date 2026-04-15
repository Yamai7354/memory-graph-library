# Migration Notes: Sprint 1 → Sprint 2

## Overview

Sprint 2 completed the separation of purely episodic logs (`SourceEvent`) from semantic knowledge (`Memory`). To accommodate this architectural upgrade, the schema and queries have significantly evolved. 

## Schema Upgrades

1. **New Memory Properties**
   - `canonical_text` (replaces `Memory.text`)
   - `summary`
   - `status` (`active`, `superseded`, `archived`)
   - `salience`
   - `scope` (`private`, `shared`, `project`, `global`)
   - `retention_class` (`ephemeral`, `standard`, `permanent`)
   - `access_count`
   - `last_accessed_at`
   - `expires_at`

2. **New Edge Types**
   - **Lineage**: `SUPERCEDES`, `DERIVED_FROM`
   - **Reasoning**: `SUPPORTS`, `CONTRADICTS`, `BLOCKS`, `RELATES_TO`

3. **Concept Taxonomy**
   - `Concept.type` added (options include `topic`, `tool`, `artifact`, `risk`, etc., see `concept_taxonomy.md`).

## Full-text Indexes

The `memoryTextIndex` full-text index has been redefined to index the new `canonical_text` and `summary` fields instead of the legacy `text` field.

```cypher
// Drop the old index
DROP INDEX memoryTextIndex IF EXISTS;

// Re-create the new one
CREATE FULLTEXT INDEX memoryTextIndex FOR (n:Memory) ON EACH [n.canonical_text, n.summary];
```

## Running the Migration

1. Provide the new ETL script with the JSONL data (`python src/etl/jsonl_to_csv.py`).
2. Run standard import instructions via Neo4j `import.cypher`. This fully supports merging the updated schema non-destructively over old logs.
3. Apply `migrate_concepts_sprint2.cypher` query to retro-fit strict concept types onto dynamically extracted legacy concepts.

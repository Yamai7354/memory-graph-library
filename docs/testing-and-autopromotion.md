# Testing and Auto-Promotion

## Testing strategy

The test suite is intentionally integration-heavy.

It verifies:
- API health and lifespan startup
- namespace creation and listing
- chat ingestion
- reflection
- promotion
- retrieval
- namespace scoping
- low-confidence quarantine behavior

## Auto-promotion rules

The pipeline promotes memory in two passes:

1. Core pass
   - candidate types: `core`
   - default threshold: `0.85`

2. Semantic pass
   - candidate types: `fact`, `preference`, `rule`
   - default threshold: `0.80`

Candidates below threshold are marked:
- `needs_review_low_confidence`

That prevents weak memories from being silently written into long-term memory.

## Pipeline order

1. ingest episode
2. reflect on episode
3. generate promotion candidates
4. auto-apply strong candidates
5. quarantine weak candidates
6. retrieve scoped memory

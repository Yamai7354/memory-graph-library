# Concept Taxonomy

The Multi-Agent Memory uses a typed concept taxonomy to classify entities mentioned in semantic memories. By strongly typing concepts, agents can query for specific *kinds* of information (e.g., finding all known `risk` concepts vs just `topic` concepts).

## Concept Types

| Type | Description | Examples |
|---|---|---|
| `topic` | General domain subjects, domains, or abstract ideas. (Default type) | `machine-learning`, `authentication` |
| `tool` | Software utilities, libraries, CLI commands, or APIs used by agents. | `docker`, `pytest`, `grep` |
| `artifact` | Specific files, documents, PRs, or deliverables created/modified. | `docs/data_model.md`, `PR-102` |
| `method` | Specific strategies, algorithms, or design patterns. | `exponential-backoff`, `merge-upsert` |
| `process` | Workflows, lifecycle stages, or established routines. | `sprint-planning`, `ci-cd-pipeline` |
| `risk` | Potential issues, blockers, vulnerabilities, or tech debt. | `race-condition`, `memory-leak` |
| `milestone` | Important deadlines, objective completions, or releases. | `v1.0-release`, `sprint-2-completion` |

## Normalization Rules

To ensure a clean and connected concept graph:
1. **Lowercase and slugify:** All concepts are converted to lowercase and slugified (e.g., "Tech Debt" -> `tech-debt`).
2. **Type Inference:** The memory distillation engine infers concept types based on keywords or event context. For example, concepts mentioned in evaluation claims containing "blocker" or "problem" may be typed as `risk`.
3. **Deduplication:** Concepts with the same semantic meaning should be merged (e.g., `ci/cd` and `ci-cd-pipeline` both normalize to `ci-cd-pipeline`).

## Queries

Concepts can be filtered by type in standard Cypher queries:
```cypher
MATCH (c:Concept {type: 'tool'})<-[:MENTIONS]-(m:Memory)
RETURN c.name, count(m) AS count
```

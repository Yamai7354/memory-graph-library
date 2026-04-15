# Multi-Agent Memory — Data Model

## Nodes

### Agent
Represents an autonomous agent in the system.

| Property     | Type     | Notes                        |
|-------------|----------|------------------------------|
| `agent_id`  | String   | **Unique**. Human-readable   |
| `name`      | String   | Display name                 |
| `role`      | String   | e.g. "planner", "critic"     |
| `created_at`| DateTime | Auto-set on creation         |

### SourceEvent
An observed event — tool call, message, action, evaluation, etc.

| Property    | Type     | Notes                              |
|------------|----------|------------------------------------|
| `event_id` | String   | **Unique**. Deterministic hash     |
| `ts`       | DateTime | When the event occurred            |
| `type`     | String   | `tool_result`, `message`, `action`, `observation`, `evaluation` |
| `channel`  | String   | Origin channel / subsystem         |
| `payload`  | String   | Raw event content                  |
| `hash`     | String   | SHA-256 of (agent_id + ts + payload) for dedup |

### Memory
A distilled, recallable item derived from one or more events.

| Property     | Type     | Notes                              |
|-------------|----------|------------------------------------|
| `memory_id` | String   | **Unique**. Deterministic hash     |
| `ts`        | DateTime | When the memory logically occurred |
| `kind`      | String   | `claim`, `plan`, `preference`, `fact`, `summary`, `mapping` |
| `canonical_text` | String | Distilled factual statement (fulltext indexed) |
| `summary`   | String   | Brief summary for quick review     |
| `confidence`| Float    | 0.0–1.0                           |
| `status`    | String   | `active`, `superseded`, `archived` |
| `source_event_id` | String | Foreign key to SourceEvent     |
| `evidence_count` | Int | Number of supporting events        |
| `salience`  | Float    | Importance score for ranking       |
| `scope`     | String   | `private`, `shared`, `project`, `global` |
| `retention_class`| String| `ephemeral`, `standard`, `permanent` |
| `expires_at`| DateTime | Optional decay expiration          |
| `embedding` | Float[]  | Optional 256-dim vector            |

### Concept
Canonical entity, topic, or concept token.

| Property      | Type     | Notes                        |
|--------------|----------|------------------------------|
| `concept_id` | String   | **Unique**. Slugified name   |
| `name`       | String   | Display label                |
| `aliases`    | String[] | Alternate names              |
| `type`       | String   | `topic`, `tool`, `artifact`, `method`, `process`, `risk`, `milestone` |

### Task _(optional)_
For Jira-style alignment.

| Property     | Type     | Notes                        |
|-------------|----------|------------------------------|
| `task_id`   | String   | **Unique**                   |
| `title`     | String   | Task description             |
| `status`    | String   | `todo`, `in_progress`, `done`|
| `created_at`| DateTime | Auto-set on creation         |

---

## Relationships

| Pattern                                  | Direction | Meaning                          |
|-----------------------------------------|-----------|----------------------------------|
| `(Agent)-[:GENERATED]->(SourceEvent)`    | →         | Agent produced this event        |
| `(SourceEvent)-[:YIELDED]->(Memory)`     | →         | Memory derived from event        |
| `(Memory)-[:MENTIONS]->(Concept)`        | →         | Memory references this concept   |
| `(Memory)-[:SUPERCEDES]->(Memory)`       | →         | Newer memory replaces older      |
| `(Memory)-[:DERIVED_FROM]->(Memory)`     | →         | Synthesized from another memory  |
| `(Memory)-[:SUPPORTS]->(Memory)`         | →         | Provides evidence for target     |
| `(Memory)-[:CONTRADICTS]->(Memory)`      | →         | Conflicts with target            |
| `(Memory)-[:BLOCKS]->(Memory)`           | →         | Prevents target from resolving   |
| `(Memory)-[:RELATES_TO]->(Memory)`       | →         | Explicit topical association     |
| `(Memory)-[:FOR_AGENT]->(Agent)`         | →         | Memory scopes to agent persona   |
| `(Task)-[:TRACKS]->(Memory)`             | →         | Task implies work on memory      |

---

## ID Strategy

| Entity       | Strategy                                          |
|-------------|---------------------------------------------------|
| `agent_id`  | Human-readable string (e.g. `"planner-alpha"`)     |
| `event_id`  | SHA-256 hash of `agent_id + ts + payload`          |
| `memory_id` | SHA-256 hash of `agent_id + ts + kind + text`      |
| `concept_id`| Slugified lowercase name (e.g. `"neo4j"`)          |
| `task_id`   | UUID v4                                            |

---

## Diagram

```mermaid
graph LR
    A[Agent] -->|GENERATED| SE[SourceEvent]
    SE -->|YIELDED| M[Memory]
    M -->|MENTIONS| C[Concept]
    M -->|RELATED_TO| M2[Memory]
    M -->|SUPERCEDES| M3[Memory]
    M -->|FOR_AGENT| A
    T[Task] -->|TRACKS| M
```

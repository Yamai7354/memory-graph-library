# Distilled Memory Contract

In Sprint 1, the `Memory.text` field often directly mirrored `SourceEvent.payload`. This meant the graph functioned primarily as an event archive rather than a semantic knowledge base. 

Sprint 2 introduces the **Distilled Memory Contract**, separating raw episodic events from synthesized semantic memories.

## 1. Memory vs. Event

*   **SourceEvent**: A raw, episodic log of something an agent did, observed, or said. It is immutable and historically bound.
*   **Memory**: A distilled, factual, or preference-based statement synthesized from one or more events. Memories have a lifecycle (salience, decay) and relate to other memories via reasoning edges (supports, contradicts).

## 2. Updated Memory Schema

A proper distilled memory must conform to the following schema:

```json
{
  "memory_id": "mem-sha256",
  "source_event_id": "evt-sha256",
  "canonical_text": "The memory subsystem ETL pipeline uses MERGE statements for idempotency.",
  "summary": "ETL uses MERGE for idempotency",
  "kind": "fact",
  "confidence": 0.9,
  "status": "active",
  "evidence_count": 1,
  "salience": 0.8,
  "scope": "shared",
  "retention_class": "standard",
  "expires_at": "2026-04-20T00:00:00Z"
}
```

## 3. Memory `kind` Yield Rules

Distinct event types yield different kinds of memories, and a single event can yield 0, 1, or multiple memories.

| Event Type | Typical Yield Count | Primary Yield Kind | Secondary Yield Kinds | Example Extraction Logic |
| :--- | :--- | :--- | :--- | :--- |
| `tool_result` | 1 | `fact` | - | Extract the final output or state change; ignore the raw stdout framing. |
| `evaluation` | 1-2 | `claim` | `preference`, `fact` | Extract the core judgment as a claim, and any subjective stance as a preference. |
| `observation` | 1-many | `fact` | `summary` | Break compound observations into isolated, single-concept facts. |
| `action` | 1 | `plan` | - | Extract intent and parameters; drop raw execution syntax. |
| `message` | 0-1 | `preference` | `claim` | Discard phatic communication (greetings); extract only novel assertions. |

## 4. Transformation Examples: Raw vs. Distilled

Here are examples demonstrating the difference between `SourceEvent.payload` and `Memory.canonical_text`.

### Example 1: `tool_result` (Fact extraction)
*   **Event Payload**: `Completed CSV generation. Output: agents.csv (3 rows), source_events.csv (6 rows), memories.csv (6 rows).`
*   **Memory Canonical Text**: `The CSV generation pipeline produced agents.csv, source_events.csv, and memories.csv.`
*   **Summary**: `CSV generation successful`
*   **Kind**: `fact`

### Example 2: `evaluation` (Claim extraction)
*   **Event Payload**: `Sprint velocity estimate: 24 story points over 2 weeks. Risk: Neo4j learning curve for team.`
*   *Yields 2 memories:*
*   **Memory 1**:
    *   **Canonical Text**: `The sprint velocity is estimated at 24 story points over a 2-week period.`
    *   **Kind**: `claim`
*   **Memory 2**:
    *   **Canonical Text**: `The team's learning curve for Neo4j presents a risk to sprint velocity.`
    *   **Kind**: `claim` (with high salience penalty for risk)

### Example 3: `message` (Preference extraction)
*   **Event Payload**: `Schema proposal looks solid but needs versioning strategy. Recommend SUPERCEDES pattern for memory updates.`
*   **Memory Canonical Text**: `Agent prefers the SUPERCEDES relationship pattern for handling memory versioning updates.`
*   **Summary**: `Prefers SUPERCEDES for versioning`
*   **Kind**: `preference`

### Example 4: `action` (Plan extraction)
*   **Event Payload**: `Started implementing jsonl_to_csv.py normalizer. Using hashlib for deterministic ID generation.`
*   **Memory Canonical Text**: `Agent is implementing a JSONL-to-CSV normalizer using hashlib for deterministic identifiers.`
*   **Summary**: `Implementing normalizer with hashlib`
*   **Kind**: `plan`

### Example 5: `observation` (Summary extraction)
*   **Event Payload**: `Query library needs 5 core queries: fulltext relevance, concept pivot, timeline, connected concepts path, embedding similarity.`
*   **Memory Canonical Text**: `The core query library consists of fulltext relevance, concept pivot, timeline, connected concepts path, and embedding similarity queries.`
*   **Summary**: `Query library has 5 core queries`
*   **Kind**: `summary`

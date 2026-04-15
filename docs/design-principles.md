# Design Principles

## 1. Do not store everything as a graph node
Raw transcripts, logs, and large documents should live outside the graph.
The graph should point to important structure and meaning.

## 2. Keep modules separate
Core, semantic, episodic, procedural, reflection, and retrieval should remain modular.

## 3. Prefer stable IDs
Every important node type should have a unique ID.

## 4. Reflection should compress, not duplicate
Reflections should extract lessons, not clone entire episodes.

## 5. Retrieval should be ranked
Do not dump all memory into context.
Rank memory by relevance, recency, importance, confidence, and project affinity.

## 6. Core memory should stay tiny
Pinned memory is precious prompt real estate.

## 7. Procedural memory should be explicit
Reusable workflows belong in their own graph, not buried in transcripts.

## 8. Semantic memory should stay durable
Facts that change frequently should be versioned or timestamped.

## 9. Episodes should be meaningful
Store meaningful events, not every tiny token-level action.

## 10. Keep graph edges useful
If a relationship does not improve retrieval, reasoning, or explainability, question whether it belongs.

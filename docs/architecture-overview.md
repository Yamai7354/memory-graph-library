# Architecture Overview

The Memory Graph Library is split into six graph modules:

1. Core Memory
2. Semantic Knowledge Graph
3. Episodic Memory
4. Procedural Memory
5. Reflection and Consolidation
6. Retrieval Routing

These modules are intentionally separated so they can be reused independently across projects.

## High-level Flow

- The user or environment produces inputs.
- The agent runtime interacts with working memory.
- The runtime reads from:
  - core memory
  - semantic memory
  - episodic memory
  - procedural memory
- episodic memory feeds reflection
- reflection updates semantic, procedural, and core memory
- retrieval routing decides what enters working memory

## Why this split matters

### Core Memory
Use for pinned truths that should stay visible.

### Semantic Memory
Use for durable facts, preferences, and structured knowledge.

### Episodic Memory
Use for past experiences, events, decisions, and outcomes.

### Procedural Memory
Use for workflows, playbooks, policies, and reusable task structure.

### Reflection
Use for summarization, lesson extraction, and memory compression.

### Retrieval Routing
Use for ranking and selecting the right memory for the current task.

## Practical Rule

Do not use the graph as a dumping ground for raw transcripts.
The graph should store structure, meaning, relationships, and retrieval hooks.

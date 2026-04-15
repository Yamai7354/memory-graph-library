# Namespace and Promotion Model

## Namespace Graph

Namespaces separate reusable memory from project-specific memory.

### Node types
- Namespace
- Project

### Relationships
- INHERITS_FROM
- OWNS_PROJECT
- CONTAINS_EPISODE
- DERIVED_FROM
- PROMOTED_FROM
- APPLIED_TO

## Recommended namespace pattern

- global
  - reusable, cross-project memory
- project_alpha
  - project-specific operational memory
- project_beta
  - another project-specific memory space

A project namespace may inherit from `global`, allowing retrieval to prefer local memory while still seeing shared durable memory.

## Promotion Pipeline

Promotion is the process that converts episodic memory into longer-lived memory.

### Stages

1. Read episode and event content
2. Generate promotion candidates
3. Classify candidate type
   - fact
   - preference
   - rule
   - core
4. Apply accepted candidates into durable memory
   - Fact
   - Preference
   - Rule
   - MemoryBlock
5. Attach provenance
   - DERIVED_FROM episode
   - PROMOTED_FROM candidate

## Why this matters

Without promotion, episodic memory grows forever and semantic memory stays hungry.
Without namespaces, one project’s memory eventually wanders into another project’s pantry.

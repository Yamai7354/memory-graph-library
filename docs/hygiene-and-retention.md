# Hygiene and Retention

## Goals

v0.7 adds graph hygiene so the memory system stays useful over time.

Main maintenance jobs:
- stale memory decay
- duplicate memory detection
- duplicate consolidation
- retention by memory type
- namespace health snapshots

## Principles

1. Decay should reduce retrieval weight, not erase truth immediately.
2. Duplicate handling should default to safe consolidation first.
3. Retention should differ by memory type.
4. Namespace health should be visible and snapshot-friendly.
5. Maintenance jobs should be repeatable and idempotent.

## Default maintenance flow

1. Compute stale scores and effective importance
2. Detect duplicate durable memories
3. Soft-merge duplicate groups
4. Apply retention rules
5. Snapshot namespace health

## Safe duplicate strategy

The default duplicate merge is soft:
- pick one canonical primary
- archive duplicate nodes
- link duplicates to primary
- preserve provenance

This keeps cleanup reversible enough for early experimentation.

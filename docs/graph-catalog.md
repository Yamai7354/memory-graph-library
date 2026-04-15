# Graph Catalog

## Core Memory Graph
Purpose:
- store pinned memory
- store agent persona
- store user profile
- store goals and constraints

Key labels:
- Agent
- MemoryBlock
- Goal
- Constraint

Key relationships:
- HAS_PERSONA
- HAS_HUMAN_CONTEXT
- HAS_GOAL
- HAS_CONSTRAINT

---

## Semantic Knowledge Graph
Purpose:
- store durable facts and relationships

Key labels:
- User
- Project
- Tool
- Model
- Concept
- Preference
- Resource

Key relationships:
- PREFERS
- WORKS_ON
- USES
- RUNS_ON
- HAS_CAPABILITY
- DEPENDS_ON
- INVOLVES

---

## Episodic Memory Graph
Purpose:
- store what happened

Key labels:
- Session
- Episode
- Event
- Observation
- Action
- Decision
- Output
- Outcome

Key relationships:
- PART_OF
- CONTAINS_EVENT
- OBSERVED_DURING
- LED_TO
- PRODUCED
- RESULTED_IN

---

## Procedural Memory Graph
Purpose:
- store reusable workflows and skills

Key labels:
- Capability
- Skill
- Workflow
- Step
- Policy
- ValidationCheck

Key relationships:
- IMPLEMENTS
- HAS_STEP
- USES_TOOL
- CONSTRAINED_BY
- VALIDATED_BY

---

## Reflection and Consolidation Graph
Purpose:
- compress and abstract episodes into reusable insight

Key labels:
- Reflection
- Summary
- Insight
- Rule
- PreferenceUpdate

Key relationships:
- DERIVED_FROM
- SUMMARIZES
- GENERALIZES_TO
- SUGGESTS_RULE
- UPDATES

---

## Retrieval Routing Graph
Purpose:
- assemble working memory candidates from all modules

Key fields:
- importance
- recency_score
- relevance_score
- confidence_score
- project_affinity

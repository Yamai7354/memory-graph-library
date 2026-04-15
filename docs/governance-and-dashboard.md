# Governance and Dashboard

## Promotion Policies

Promotion policies define how aggressively episodic memory becomes durable memory.

### Scope levels
- global default
- namespace-level override
- project-level override

### Main knobs
- semantic_threshold
- core_threshold
- auto_approve_high_confidence
- require_human_review_for_core
- enable_auto_apply

## Human Review Queue

The review queue stores candidates that need a person to approve or reject them.

### Typical reasons
- low confidence
- policy requires review
- candidate type is core
- candidate text is too short or too vague

### States
- pending
- approved
- rejected

## Metrics Dashboard

The dashboard answers:
- how many nodes and relationships exist
- how many pending review items exist
- how many candidates were auto-applied
- how many were quarantined
- whether indexes are online
- how memory is distributed by namespace and label

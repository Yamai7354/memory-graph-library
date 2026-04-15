# Orchestrator Example

Use this repo pattern in a multi-agent orchestrator by mapping:

- core memory -> system mission, agent roles, human preferences
- semantic memory -> agent registry, tool registry, model registry
- episodic memory -> runs, tasks, retries, failures, successes
- procedural memory -> playbooks, routing rules, escalation flows
- reflection -> post-run analysis and policy refinement
- retrieval -> assemble execution context for the current task

Recommended additions:
- add project affinity scoring
- track confidence per agent result
- link outputs to external artifacts instead of storing everything in the graph

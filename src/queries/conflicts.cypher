// ============================================================
// Conflicts query — finds semantic contradictions in memories
// Parameters: $agent_id (optional), $limit (default 20)
// ============================================================

MATCH (m1:Memory)-[r:CONTRADICTS]->(m2:Memory)
WHERE ($agent_id IS NULL OR (m1)-[:FOR_AGENT]->(:Agent {agent_id: $agent_id}))
RETURN m1.memory_id AS source__id,
       m1.canonical_text AS source_text,
       m2.memory_id AS target_id,
       m2.canonical_text AS target_text,
       m1.ts AS ts
ORDER BY m1.ts DESC
LIMIT $limit;

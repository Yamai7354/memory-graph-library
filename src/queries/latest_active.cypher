// ============================================================
// Latest active memory query — retrieves the most up-to-date
// semantic memory for an agent, excluding superseded ones.
// Parameters: $agent_id, $limit (default 20)
// ============================================================

MATCH (m:Memory)-[:FOR_AGENT]->(:Agent {agent_id: $agent_id})
WHERE m.status = 'active'
  AND NOT (m)-[:SUPERCEDES]->(:Memory) // ensure it's not a source of supersedes if status tracking fails, though status = active should be enough
RETURN m.memory_id AS memory_id,
       m.ts AS ts,
       m.canonical_text AS text,
       m.kind AS kind
ORDER BY m.ts DESC
LIMIT $limit;

// ============================================================
// Shared team memory
// Parameters: $limit (default 20)
// ============================================================

// Finds highly salient memories that are shared across the team
MATCH (m:Memory {status: 'active'})
WHERE m.scope IN ['shared', 'project', 'global']
MATCH (m)-[:FOR_AGENT]->(a:Agent)
WITH m, count(a) AS agent_count, collect(a.agent_id) AS agents
WHERE agent_count >= 1

RETURN m.memory_id AS memory_id,
       m.canonical_text AS text,
       m.salience AS salience,
       m.scope AS scope,
       agents
ORDER BY m.salience DESC, m.ts DESC
LIMIT $limit;

// ============================================================
// Timeline query — memories in a time window for an agent
// Parameters: $agent_id (optional), $start (ISO datetime), $end (ISO datetime), $scope_filter (default 'shared'), $limit
// ============================================================

MATCH (m:Memory)
WHERE ($agent_id IS NULL OR (m)-[:FOR_AGENT]->(:Agent {agent_id: $agent_id}))
  AND m.status = 'active'
  AND ($scope_filter IS NULL OR m.scope = $scope_filter OR m.scope = 'global')
  AND ($start IS NULL OR m.ts >= datetime($start))
  AND ($end IS NULL OR m.ts <= datetime($end))
RETURN m.memory_id AS memory_id,
       m.ts        AS ts,
       m.kind      AS kind,
       m.canonical_text AS text,
       m.scope     AS scope,
       m.confidence AS confidence
ORDER BY m.ts ASC
LIMIT $limit;

// ============================================================
// Fulltext relevance query — scoped to an agent or project
// Parameters: $q (search text), $agent_id (optional), $scope_filter (default 'shared'), $limit (default 10)
// ============================================================

CALL db.index.fulltext.queryNodes("memoryTextIndex", $q) YIELD node, score
WHERE node.status = 'active'
  AND ($scope_filter IS NULL OR node.scope = $scope_filter OR node.scope = 'global')
  AND ($agent_id IS NULL OR (node)-[:FOR_AGENT]->(:Agent {agent_id: $agent_id}))

// Base FT score * (salience) * time_decay
WITH node, score, node.salience AS salience,
     duration.inDays(node.ts, datetime()).days AS days_old
WITH node, score, salience, days_old,
     score * (coalesce(salience, 0.5) + 0.5) * exp(-0.01 * days_old) AS blended_score

RETURN node.memory_id AS memory_id,
       node.canonical_text AS text,
       node.summary AS summary,
       node.kind AS kind,
       node.scope AS scope,
       node.ts AS ts,
       blended_score
ORDER BY blended_score DESC
LIMIT $limit;

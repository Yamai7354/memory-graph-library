// ============================================================
// Concept queries
// ============================================================

// ----- 1. Concept pivot — memories that mention a concept -----
// Parameters: $concept (concept name), $type (optional concept type), $limit (default 20)

MATCH (c:Concept)
WHERE ($concept IS NULL OR c.name = $concept)
  AND ($type IS NULL OR c.type = $type)
MATCH (m:Memory)-[:MENTIONS]->(c)
OPTIONAL MATCH (m)-[:FOR_AGENT]->(a:Agent)
RETURN m.memory_id AS memory_id,
       m.ts        AS ts,
       m.kind      AS kind,
       m.canonical_text AS text,
       c.name      AS concept_name,
       c.type      AS concept_type,
       a.agent_id  AS agent_id
ORDER BY m.ts DESC
LIMIT $limit;


// ----- 2. Connected concepts — shortest path between two concepts -----
// Parameters: $c1 (concept name), $c2 (concept name)

MATCH (c1:Concept {name: $c1}), (c2:Concept {name: $c2})
MATCH p = shortestPath((c1)<-[:MENTIONS*..8]-(c2))
RETURN p
LIMIT 5;

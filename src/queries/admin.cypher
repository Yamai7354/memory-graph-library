// ============================================================
// Admin / debugging queries
// ============================================================

// ----- 1. Subgraph for agent + day -----
// Parameters: $agent_id, $date (ISO date string, e.g. "2026-03-20")

MATCH (a:Agent {agent_id: $agent_id})<-[:FOR_AGENT]-(m:Memory)
WHERE m.ts >= datetime($date + "T00:00:00Z")
  AND m.ts <  datetime($date + "T00:00:00Z") + duration("P1D")
OPTIONAL MATCH (m)-[:MENTIONS]->(c:Concept)
OPTIONAL MATCH (e:SourceEvent)-[:YIELDED]->(m)
RETURN a, m, c, e
ORDER BY m.ts ASC;


// ----- 2. Memory lineage (version chain via SUPERCEDES) -----
// Parameters: $memory_id

MATCH (m:Memory {memory_id: $memory_id})
OPTIONAL MATCH chain = (m)-[:SUPERCEDES*]->(older:Memory)
RETURN m.memory_id  AS current_id,
       m.text       AS current_text,
       m.ts         AS current_ts,
       [n IN nodes(chain) | n.memory_id] AS version_chain,
       [n IN nodes(chain) | n.ts]        AS version_timestamps;


// ----- 3. Graph statistics -----

CALL db.labels() YIELD label
CALL apoc.cypher.run("MATCH (n:" + label + ") RETURN count(n) AS count", {}) YIELD value
RETURN label, value.count AS count;


// ----- 4. Relationship counts -----

MATCH ()-[r]->()
RETURN type(r) AS rel_type, count(r) AS count
ORDER BY count DESC;

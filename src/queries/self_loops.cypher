// ============================================================
// Self-loop reasoning edges query
// For validation (returns loops) or repair (deletes loops)
// ============================================================

// Part 1: Validation Query — returning existing self-loops
MATCH (m:Memory)-[r]->(m)
RETURN m.memory_id AS memory_id,
       m.canonical_text AS text,
       type(r) AS rel_type
ORDER BY rel_type;

// Uncomment to run Part 2: Repair Script — safely deleting existing self-loops
// MATCH (m:Memory)-[r]->(m)
// DELETE r;

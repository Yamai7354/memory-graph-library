// ============================================================
// Supported query — finds memories that support a target memory
// Parameters: $memory_id
// ============================================================

MATCH (source:Memory)-[r:SUPPORTS]->(target:Memory {memory_id: $memory_id})
RETURN source.memory_id AS supporting_id,
       source.canonical_text AS supporting_text,
       source.confidence AS confidence,
       source.ts AS ts
ORDER BY source.ts DESC;

// ============================================================
// Vector similarity query (optional — requires vector index)
// Parameters: $embedding (float list), $agent_id, $k (default 10)
// ============================================================

// Uncomment and use when memoryEmbeddingIndex is created:
//
// CALL db.index.vector.queryNodes(
//   "memoryEmbeddingIndex", $k,
//   toFloatList($embedding)
// ) YIELD node, score
// MATCH (node)-[:FOR_AGENT]->(:Agent {agent_id: $agent_id})
// RETURN node.memory_id AS memory_id,
//        node.text      AS text,
//        node.kind      AS kind,
//        score
// ORDER BY score DESC;

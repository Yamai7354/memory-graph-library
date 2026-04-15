MATCH (n)
WHERE n:MemoryBlock OR n:Episode OR n:Concept OR n:Workflow OR n:Preference
WITH n,
     coalesce(n.importance, 0.5) AS importance,
     coalesce(n.recency_score, 0.5) AS recency,
     coalesce(n.relevance_score, 0.5) AS relevance,
     coalesce(n.confidence_score, 0.5) AS confidence
RETURN labels(n) AS labels,
       n.id AS id,
       coalesce(n.summary, n.content, n.name) AS memory_text,
       (importance * 0.35 + recency * 0.20 + relevance * 0.30 + confidence * 0.15) AS memory_score
ORDER BY memory_score DESC
LIMIT 20;

MATCH (r:Reflection)-[:DERIVED_FROM]->(e:Episode)
OPTIONAL MATCH (r)-[:GENERALIZES_TO]->(i:Insight)
RETURN e.id AS episode_id, e.summary AS episode_summary, collect(i.content) AS insights;

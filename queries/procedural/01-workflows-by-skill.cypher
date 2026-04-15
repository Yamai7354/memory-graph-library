MATCH (s:Skill)-[:IMPLEMENTS]->(w:Workflow)
RETURN s.name AS skill, collect(w.name) AS workflows;

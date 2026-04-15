MATCH (p:Project {id: "project_memory_graph_library"})-[:INVOLVES]->(c:Concept)
RETURN p.name AS project, collect(c.name) AS concepts;

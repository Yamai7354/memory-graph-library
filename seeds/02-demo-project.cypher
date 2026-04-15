MERGE (proj:Project {namespace: "global", id: "project_memory_graph_library"})
SET proj.name = "Memory Graph Library",
    proj.status = "prototype",
    proj.importance = 0.9,
    proj.project_id = "project_memory_graph_library";

MERGE (tool1:Tool {namespace: "global", id: "tool_neo4j"})
SET tool1.name = "Neo4j",
    tool1.project_id = "global";

MERGE (tool2:Tool {namespace: "global", id: "tool_mermaid"})
SET tool2.name = "Mermaid",
    tool2.project_id = "global";

MERGE (concept1:Concept {namespace: "global", id: "concept_semantic_memory"})
SET concept1.name = "Semantic Memory",
    concept1.project_id = "global";

MERGE (concept2:Concept {namespace: "global", id: "concept_episodic_memory"})
SET concept2.name = "Episodic Memory",
    concept2.project_id = "global";

MERGE (concept3:Concept {namespace: "global", id: "concept_procedural_memory"})
SET concept3.name = "Procedural Memory",
    concept3.project_id = "global";

MERGE (proj)-[:USES]->(tool1);
MERGE (proj)-[:USES]->(tool2);
MERGE (proj)-[:INVOLVES]->(concept1);
MERGE (proj)-[:INVOLVES]->(concept2);
MERGE (proj)-[:INVOLVES]->(concept3);

MERGE (cap:Capability {namespace: "global", id: "cap_memory_design"})
SET cap.name = "Memory System Design",
    cap.project_id = "global";

MERGE (skill:Skill {namespace: "global", id: "skill_graph_modeling"})
SET skill.name = "Graph Modeling",
    skill.project_id = "global";

MERGE (wf:Workflow {namespace: "global", id: "wf_build_memory_library"})
SET wf.name = "Build Memory Graph Library",
    wf.project_id = "project_memory_graph_library",
    wf.importance = 0.8,
    wf.relevance_score = 0.8;

MERGE (step1:Step {namespace: "global", id: "step_define_modules"})
SET step1.name = "Define graph modules",
    step1.order = 1,
    step1.project_id = "project_memory_graph_library";

MERGE (step2:Step {namespace: "global", id: "step_create_schema"})
SET step2.name = "Create schema and constraints",
    step2.order = 2,
    step2.project_id = "project_memory_graph_library";

MERGE (tool:Tool {namespace: "global", id: "tool_neo4j"})
ON CREATE SET tool.name = "Neo4j", tool.project_id = "global";

MERGE (cap)-[:IMPLEMENTS]->(skill);
MERGE (skill)-[:IMPLEMENTS]->(wf);
MERGE (wf)-[:HAS_STEP]->(step1);
MERGE (wf)-[:HAS_STEP]->(step2);
MERGE (step2)-[:USES_TOOL]->(tool);

MERGE (global:Namespace {id: "global"})
SET global.kind = "shared",
    global.description = "Shared reusable memory";

MERGE (alpha:Namespace {id: "project_memory_graph_library"})
SET alpha.kind = "project",
    alpha.description = "Project namespace for Memory Graph Library";

MERGE (alpha)-[:INHERITS_FROM]->(global);

MERGE (proj:Project {namespace: "project_memory_graph_library", id: "project_memory_graph_library"})
SET proj.name = "Memory Graph Library",
    proj.status = "prototype",
    proj.project_id = "project_memory_graph_library";

MERGE (alpha)-[:OWNS_PROJECT]->(proj);

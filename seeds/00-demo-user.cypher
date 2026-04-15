MERGE (u:User {namespace: "global", id: "user_randy"})
SET u.name = "Randy",
    u.created_at = datetime(),
    u.source = "seed",
    u.project_id = "project_memory_graph_library";

MERGE (p1:Preference {namespace: "global", id: "pref_local_first"})
SET p1.name = "Local-first AI",
    p1.value = "preferred",
    p1.importance = 0.9,
    p1.project_id = "global";

MERGE (p2:Preference {namespace: "global", id: "pref_graph_memory"})
SET p2.name = "Graph-based memory",
    p2.value = "preferred",
    p2.importance = 0.85,
    p2.project_id = "global";

MERGE (u)-[:PREFERS]->(p1);
MERGE (u)-[:PREFERS]->(p2);

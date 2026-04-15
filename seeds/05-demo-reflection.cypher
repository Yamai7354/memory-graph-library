MERGE (e:Episode {namespace: "global", id: "episode_001"})
ON CREATE SET e.summary = "User requested a starter pack";

MERGE (r:Reflection {namespace: "global", id: "reflection_001"})
SET r.timestamp = datetime(),
    r.summary = "Modular graph separation is important for reuse",
    r.project_id = "project_memory_graph_library";

MERGE (s:Summary {namespace: "global", id: "summary_001"})
SET s.content = "The memory graph library should separate semantic, episodic, procedural, and retrieval concerns.",
    s.project_id = "project_memory_graph_library";

MERGE (i:Insight {namespace: "global", id: "insight_001"})
SET i.content = "Modular memory graphs reduce coupling and improve reuse.",
    i.project_id = "project_memory_graph_library",
    i.importance = 0.8,
    i.relevance_score = 0.85;

MERGE (rule:Rule {namespace: "global", id: "rule_001"})
SET rule.content = "Do not mix raw transcript storage with semantic graph nodes.",
    rule.project_id = "project_memory_graph_library";

MERGE (pref:PreferenceUpdate {namespace: "global", id: "pref_update_001"})
SET pref.content = "Favor reusable graph modules over monolithic graph schemas.",
    pref.project_id = "project_memory_graph_library";

MERGE (r)-[:DERIVED_FROM]->(e);
MERGE (r)-[:SUMMARIZES]->(s);
MERGE (r)-[:GENERALIZES_TO]->(i);
MERGE (i)-[:SUGGESTS_RULE]->(rule);
MERGE (i)-[:UPDATES]->(pref);

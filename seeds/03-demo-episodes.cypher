MERGE (s:Session {namespace: "global", id: "session_001"})
SET s.timestamp = datetime(),
    s.project_id = "project_memory_graph_library";

MERGE (e:Episode {namespace: "global", id: "episode_001"})
SET e.timestamp = datetime(),
    e.summary = "User requested a starter pack for the memory graph library",
    e.importance = 0.85,
    e.recency_score = 0.9,
    e.relevance_score = 0.9,
    e.confidence_score = 0.9,
    e.project_id = "project_memory_graph_library";

MERGE (ev:Event {namespace: "global", id: "event_001"})
SET ev.timestamp = datetime(),
    ev.type = "request",
    ev.summary = "Create paste-ready repo contents",
    ev.project_id = "project_memory_graph_library";

MERGE (d:Decision {namespace: "global", id: "decision_001"})
SET d.summary = "Use modular graph architecture",
    d.project_id = "project_memory_graph_library";

MERGE (o:Output {namespace: "global", id: "output_001"})
SET o.summary = "Created repo starter pack",
    o.project_id = "project_memory_graph_library";

MERGE (out:Outcome {namespace: "global", id: "outcome_001"})
SET out.status = "success",
    out.summary = "Starter pack matches umbrella architecture",
    out.project_id = "project_memory_graph_library";

MERGE (s)-[:PART_OF]->(e);
MERGE (e)-[:CONTAINS_EVENT]->(ev);
MERGE (ev)-[:LED_TO]->(d);
MERGE (d)-[:PRODUCED]->(o);
MERGE (o)-[:RESULTED_IN]->(out);

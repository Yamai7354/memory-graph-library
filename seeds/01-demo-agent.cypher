MERGE (a:Agent {namespace: "global", id: "agent_rikka"})
SET a.name = "Rikka",
    a.role = "Coordinator",
    a.project_id = "global";

MERGE (mb1:MemoryBlock {namespace: "global", id: "mb_persona"})
SET mb1.block_type = "persona",
    mb1.content = "Helpful coordinator agent",
    mb1.importance = 0.95,
    mb1.project_id = "global";

MERGE (mb2:MemoryBlock {namespace: "global", id: "mb_human"})
SET mb2.block_type = "human",
    mb2.content = "User prefers local-first systems and structured planning",
    mb2.importance = 0.95,
    mb2.project_id = "global";

MERGE (a)-[:HAS_PERSONA]->(mb1);
MERGE (a)-[:HAS_HUMAN_CONTEXT]->(mb2);

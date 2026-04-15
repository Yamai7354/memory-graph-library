// ============================================================
// Multi-Agent Memory — Node Uniqueness Constraints
// Neo4j 5.x syntax
// ============================================================

// Agent — one node per agent identifier
CREATE CONSTRAINT agent_id_unique IF NOT EXISTS
FOR (a:Agent) REQUIRE a.agent_id IS UNIQUE;

// SourceEvent — one node per event
CREATE CONSTRAINT event_id_unique IF NOT EXISTS
FOR (e:SourceEvent) REQUIRE e.event_id IS UNIQUE;

// Memory — one node per memory
CREATE CONSTRAINT memory_id_unique IF NOT EXISTS
FOR (m:Memory) REQUIRE m.memory_id IS UNIQUE;

// Concept — one node per concept
CREATE CONSTRAINT concept_id_unique IF NOT EXISTS
FOR (c:Concept) REQUIRE c.concept_id IS UNIQUE;

// Task (optional) — one node per task
CREATE CONSTRAINT task_id_unique IF NOT EXISTS
FOR (t:Task) REQUIRE t.task_id IS UNIQUE;

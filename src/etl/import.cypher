// ============================================================
// Multi-Agent Memory — Graph Import (MERGE-based upserts)
// Loads CSVs from the Neo4j /import directory.
// Run constraints.cypher and indexes.cypher BEFORE this file.
// ============================================================

// ----- 1. Load Agents -----
LOAD CSV WITH HEADERS FROM 'file:///agents.csv' AS row
MERGE (a:Agent {agent_id: row.agent_id})
ON CREATE SET
  a.name       = row.name,
  a.role       = row.role,
  a.created_at = datetime(row.created_at);

// ----- 2. Load SourceEvents + link to Agent -----
LOAD CSV WITH HEADERS FROM 'file:///source_events.csv' AS row
MERGE (e:SourceEvent {event_id: row.event_id})
ON CREATE SET
  e.ts      = datetime(row.ts),
  e.type    = row.type,
  e.channel = row.channel,
  e.payload = row.payload,
  e.hash    = row.hash
WITH e, row
MATCH (a:Agent {agent_id: row.agent_id})
MERGE (a)-[:GENERATED]->(e);

// ----- 3. Load Memories + link to SourceEvent + Agent -----
LOAD CSV WITH HEADERS FROM 'file:///memories.csv' AS row
MERGE (m:Memory {memory_id: row.memory_id})
ON CREATE SET
  m.ts              = datetime(row.ts),
  m.kind            = row.kind,
  m.canonical_text  = row.canonical_text,
  m.summary         = row.summary,
  m.confidence      = toFloat(row.confidence),
  m.status          = row.status,
  m.evidence_count  = toInteger(row.evidence_count),
  m.salience        = toFloat(row.salience),
  m.scope           = row.scope,
  m.retention_class = row.retention_class,
  m.created_from    = row.created_from,
  m.access_count    = toInteger(row.access_count),
  m.last_accessed_at= datetime(row.last_accessed_at),
  m.expires_at      = CASE WHEN row.expires_at <> '' THEN datetime(row.expires_at) ELSE null END
WITH m, row
MATCH (e:SourceEvent {event_id: row.event_id})
MERGE (e)-[:YIELDED]->(m)
WITH m, row
MATCH (a:Agent {agent_id: row.agent_id})
MERGE (m)-[:FOR_AGENT]->(a);

// ----- 4. Load Concepts -----
LOAD CSV WITH HEADERS FROM 'file:///concepts.csv' AS row
MERGE (c:Concept {concept_id: row.concept_id})
ON CREATE SET
  c.name = row.name,
  c.type = row.type;

// ----- 5. Load Memory → Concept mentions -----
LOAD CSV WITH HEADERS FROM 'file:///memory_mentions.csv' AS row
MATCH (m:Memory {memory_id: row.memory_id})
MATCH (c:Concept {concept_id: row.concept_id})
MERGE (m)-[:MENTIONS]->(c);

// ----- 6. Load Memory Lineage (SUPERCEDES, DERIVED_FROM) -----
LOAD CSV WITH HEADERS FROM 'file:///memory_lineage.csv' AS row
MATCH (source:Memory {memory_id: row.source_id})
MATCH (target:Memory {memory_id: row.target_id})
CALL apoc.merge.relationship(source, row.type, {}, {}, target, {}) YIELD rel
WITH source, target, row, rel
WHERE row.type = 'SUPERCEDES'
SET target.status = 'superseded';

// ----- 7. Load Reasoning Edges (SUPPORTS, CONTRADICTS, BLOCKS, RELATES_TO) -----
LOAD CSV WITH HEADERS FROM 'file:///memory_edges.csv' AS row
MATCH (source:Memory {memory_id: row.source_id})
MATCH (target:Memory {memory_id: row.target_id})
WHERE source <> target
CALL apoc.merge.relationship(source, row.type, {}, {}, target, {}) YIELD rel
RETURN count(*);

// ============================================================
// Multi-Agent Memory — Indexes
// Neo4j 5.x syntax
// ============================================================
// ----- Composite / range indexes -----
// Fast lookups by timestamp + kind for timeline queries
CREATE INDEX memory_ts_kind IF NOT EXISTS
FOR (m:Memory)
ON (m.ts, m.kind);

// Agent lookup by name
CREATE INDEX agent_name IF NOT EXISTS
FOR (a:Agent)
ON (a.name);

// SourceEvent by timestamp for range scans
CREATE INDEX event_ts IF NOT EXISTS
FOR (e:SourceEvent)
ON (e.ts);

// ----- Fulltext index on Memory.text -----

CREATE FULLTEXT INDEX memoryTextIndex IF NOT EXISTS
FOR (m:Memory)
ON EACH [m.canonical_text, m.summary];

// ----- Vector index on Memory.embedding (optional) -----
// Uncomment when embeddings are loaded.
CREATE VECTOR INDEX memoryEmbeddingIndex IF NOT EXISTS FOR (m:Memory) ON m.embedding
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 256,
    `vector.similarity_function`: 'cosine'
  }
};
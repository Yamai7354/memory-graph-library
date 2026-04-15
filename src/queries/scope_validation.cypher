// ============================================================
// Scope validation query — returns memories grouped by scope
// ============================================================

MATCH (m:Memory)
RETURN m.scope AS scope,
       count(m) AS count,
       collect(m.canonical_text)[0..3] AS examples
ORDER BY count DESC;

// ============================================================
// Migration script: Set types for existing concepts
// Run this on Sprint 1 databases to upgrade to Sprint 2
// ============================================================

MATCH (c:Concept)
WHERE c.type IS NULL OR c.type = 'topic'
WITH c, toLower(c.name) AS name

// Set default type
SET c.type = 'topic'

// Apply heuristic rules for Sprint 2 types
WITH c, name
WHERE name CONTAINS 'risk' OR name CONTAINS 'issue' OR name CONTAINS 'bug' OR name CONTAINS 'debt'
SET c.type = 'risk'

WITH c, name
WHERE name CONTAINS 'tool' OR name CONTAINS 'lib' OR name CONTAINS 'pytest' OR name IN ['docker', 'neo4j']
SET c.type = 'tool'

WITH c, name
WHERE name CONTAINS '.md' OR name CONTAINS '.py' OR name CONTAINS '.csv' OR name CONTAINS '.json'
SET c.type = 'artifact'

WITH c, name
WHERE name CONTAINS 'planning' OR name CONTAINS 'sprint' OR name CONTAINS 'process'
SET c.type = 'process'

RETURN count(*) AS migrated_concepts;

// ============================================================
// Lifecycle: Decay calculations
// Calculate semantic decay for memories based on retention_class, salience, and last_accessed_at.
// ============================================================

MATCH (m:Memory {status: 'active'})
WHERE m.retention_class <> 'permanent'

// Calculate days since last access
WITH m, duration.inDays(m.last_accessed_at, datetime()).days AS days_since_access

// Base decay rate depends on retention class
WITH m, days_since_access,
     CASE m.retention_class
        WHEN 'ephemeral' THEN 0.1
        WHEN 'standard' THEN 0.02
        ELSE 0.0
     END AS daily_decay_rate

// Calculate new decay_score (salience decays over time, offset by access count)
WITH m, days_since_access, daily_decay_rate,
     m.salience * exp(-1 * daily_decay_rate * days_since_access) AS decayed_salience

RETURN m.memory_id AS memory_id,
       m.canonical_text AS text,
       m.retention_class AS retention_class,
       m.salience AS original_salience,
       m.access_count AS access_count,
       days_since_access,
       decayed_salience AS current_decay_score
ORDER BY decayed_salience ASC
LIMIT 20;

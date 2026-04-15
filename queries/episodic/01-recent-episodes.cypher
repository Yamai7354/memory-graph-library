MATCH (e:Episode)
RETURN e.id, e.summary, e.timestamp
ORDER BY e.timestamp DESC
LIMIT 10;

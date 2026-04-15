MATCH (e:Episode)-[:CONTAINS_EVENT]->(:Event)-[:LED_TO]->(:Decision)-[:PRODUCED]->(:Output)-[:RESULTED_IN]->(o:Outcome)
WHERE o.status = "success"
RETURN e.id, e.summary, o.status;

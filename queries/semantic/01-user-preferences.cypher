MATCH (u:User {id: "user_randy"})-[:PREFERS]->(p:Preference)
RETURN u.name AS user, collect(p.name) AS preferences;

MERGE (r1:RetentionPolicy {namespace: "global", id: "ret_episode_default"})
SET r1.project_id = "global",
    r1.target_label = "Episode",
    r1.max_age_days = 45,
    r1.action = "archive";

MERGE (r2:RetentionPolicy {namespace: "global", id: "ret_event_default"})
SET r2.project_id = "global",
    r2.target_label = "Event",
    r2.max_age_days = 30,
    r2.action = "archive";

MERGE (r3:RetentionPolicy {namespace: "global", id: "ret_session_default"})
SET r3.project_id = "global",
    r3.target_label = "Session",
    r3.max_age_days = 45,
    r3.action = "archive";

MERGE (r4:RetentionPolicy {namespace: "global", id: "ret_reflection_default"})
SET r4.project_id = "global",
    r4.target_label = "Reflection",
    r4.max_age_days = 90,
    r4.action = "archive";

MERGE (r5:RetentionPolicy {namespace: "global", id: "ret_summary_default"})
SET r5.project_id = "global",
    r5.target_label = "Summary",
    r5.max_age_days = 90,
    r5.action = "archive";

MERGE (r6:RetentionPolicy {namespace: "global", id: "ret_promotion_candidate_default"})
SET r6.project_id = "global",
    r6.target_label = "PromotionCandidate",
    r6.max_age_days = 14,
    r6.action = "delete";

MERGE (r7:RetentionPolicy {namespace: "global", id: "ret_review_item_default"})
SET r7.project_id = "global",
    r7.target_label = "ReviewItem",
    r7.max_age_days = 60,
    r7.action = "archive";

MERGE (r8:RetentionPolicy {namespace: "project_memory_graph_library", id: "ret_episode_project_override"})
SET r8.project_id = "project_memory_graph_library",
    r8.target_label = "Episode",
    r8.max_age_days = 60,
    r8.action = "archive";

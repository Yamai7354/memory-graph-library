MERGE (p1:PromotionPolicy {namespace: "global", id: "policy_global_default"})
SET p1.scope_level = "global",
    p1.project_id = "global",
    p1.name = "Global Default Policy",
    p1.semantic_threshold = 0.80,
    p1.core_threshold = 0.85,
    p1.auto_approve_high_confidence = true,
    p1.require_human_review_for_core = true,
    p1.enable_auto_apply = true;

MERGE (p2:PromotionPolicy {namespace: "project_memory_graph_library", id: "policy_project_default"})
SET p2.scope_level = "project",
    p2.project_id = "project_memory_graph_library",
    p2.name = "Memory Graph Library Policy",
    p2.semantic_threshold = 0.78,
    p2.core_threshold = 0.88,
    p2.auto_approve_high_confidence = true,
    p2.require_human_review_for_core = true,
    p2.enable_auto_apply = true;

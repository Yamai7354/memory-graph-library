MERGE (m1:DuplicateMergePolicy {namespace: "global", id: "dup_fact_default"})
SET m1.project_id = "global",
    m1.target_label = "Fact",
    m1.mode = "soft";

MERGE (m2:DuplicateMergePolicy {namespace: "global", id: "dup_rule_default"})
SET m2.project_id = "global",
    m2.target_label = "Rule",
    m2.mode = "soft";

MERGE (m3:DuplicateMergePolicy {namespace: "global", id: "dup_insight_default"})
SET m3.project_id = "global",
    m3.target_label = "Insight",
    m3.mode = "soft";

MERGE (m4:DuplicateMergePolicy {namespace: "global", id: "dup_preference_default"})
SET m4.project_id = "global",
    m4.target_label = "Preference",
    m4.mode = "soft";

MERGE (m5:DuplicateMergePolicy {namespace: "global", id: "dup_memoryblock_default"})
SET m5.project_id = "global",
    m5.target_label = "MemoryBlock",
    m5.mode = "ignore";

MERGE (j1:AutomationJob {namespace: "project_memory_graph_library", id: "job_daily_maintenance"})
SET j1.name = "Daily Maintenance",
    j1.job_type = "maintenance",
    j1.trigger_type = "cron",
    j1.cron_expr = "0 3 * * *",
    j1.enabled = true,
    j1.project_id = "project_memory_graph_library",
    j1.decay_window_days = 30,
    j1.decay_weight = 0.5,
    j1.resolve_duplicates = true,
    j1.apply_retention = true,
    j1.snapshot_health = true,
    j1.dry_run = false;

MERGE (j2:AutomationJob {namespace: "project_memory_graph_library", id: "job_review_sla"})
SET j2.name = "Review SLA Check",
    j2.job_type = "review_sla",
    j2.trigger_type = "interval",
    j2.interval_minutes = 60,
    j2.enabled = true,
    j2.project_id = "project_memory_graph_library",
    j2.sla_hours = 24;

MERGE (j3:AutomationJob {namespace: "project_memory_graph_library", id: "job_drift_snapshot"})
SET j3.name = "Nightly Drift Snapshot",
    j3.job_type = "drift_snapshot",
    j3.trigger_type = "cron",
    j3.cron_expr = "15 3 * * *",
    j3.enabled = true,
    j3.project_id = "project_memory_graph_library",
    j3.node_growth_threshold = 0.35,
    j3.pending_review_growth_threshold = 5,
    j3.duplicate_growth_threshold = 2;

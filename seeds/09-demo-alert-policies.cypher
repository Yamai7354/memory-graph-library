MERGE (p1:AlertPolicy {namespace: "global", id: "alert_policy_review_sla"})
SET p1.project_id = "global",
    p1.alert_type = "review_sla",
    p1.name = "Review SLA Policy",
    p1.dedupe_window_minutes = 60,
    p1.escalate_after_hours = 24,
    p1.escalate_severity = "critical";

MERGE (p2:AlertPolicy {namespace: "global", id: "alert_policy_namespace_drift"})
SET p2.project_id = "global",
    p2.alert_type = "namespace_drift",
    p2.name = "Namespace Drift Policy",
    p2.dedupe_window_minutes = 180,
    p2.escalate_after_hours = 12,
    p2.escalate_severity = "critical";

MERGE (p3:AlertPolicy {namespace: "project_memory_graph_library", id: "alert_policy_project_review_sla"})
SET p3.project_id = "project_memory_graph_library",
    p3.alert_type = "review_sla",
    p3.name = "Project Review SLA Policy",
    p3.dedupe_window_minutes = 30,
    p3.escalate_after_hours = 8,
    p3.escalate_severity = "critical";

CREATE CONSTRAINT namespace_id_unique IF NOT EXISTS
FOR (n:Namespace) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT user_ns_id_unique IF NOT EXISTS
FOR (n:User) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT agent_ns_id_unique IF NOT EXISTS
FOR (n:Agent) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT project_ns_id_unique IF NOT EXISTS
FOR (n:Project) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT tool_ns_id_unique IF NOT EXISTS
FOR (n:Tool) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT model_ns_id_unique IF NOT EXISTS
FOR (n:Model) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT concept_ns_id_unique IF NOT EXISTS
FOR (n:Concept) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT preference_ns_id_unique IF NOT EXISTS
FOR (n:Preference) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT fact_ns_id_unique IF NOT EXISTS
FOR (n:Fact) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT session_ns_id_unique IF NOT EXISTS
FOR (n:Session) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT episode_ns_id_unique IF NOT EXISTS
FOR (n:Episode) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT event_ns_id_unique IF NOT EXISTS
FOR (n:Event) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT decision_ns_id_unique IF NOT EXISTS
FOR (n:Decision) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT output_ns_id_unique IF NOT EXISTS
FOR (n:Output) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT outcome_ns_id_unique IF NOT EXISTS
FOR (n:Outcome) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT workflow_ns_id_unique IF NOT EXISTS
FOR (n:Workflow) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT skill_ns_id_unique IF NOT EXISTS
FOR (n:Skill) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT capability_ns_id_unique IF NOT EXISTS
FOR (n:Capability) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT memory_block_ns_id_unique IF NOT EXISTS
FOR (n:MemoryBlock) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT reflection_ns_id_unique IF NOT EXISTS
FOR (n:Reflection) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT summary_ns_id_unique IF NOT EXISTS
FOR (n:Summary) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT insight_ns_id_unique IF NOT EXISTS
FOR (n:Insight) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT rule_ns_id_unique IF NOT EXISTS
FOR (n:Rule) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT preference_update_ns_id_unique IF NOT EXISTS
FOR (n:PreferenceUpdate) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT promotion_batch_ns_id_unique IF NOT EXISTS
FOR (n:PromotionBatch) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT promotion_candidate_ns_id_unique IF NOT EXISTS
FOR (n:PromotionCandidate) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT promotion_policy_ns_id_unique IF NOT EXISTS
FOR (n:PromotionPolicy) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT review_queue_ns_id_unique IF NOT EXISTS
FOR (n:ReviewQueue) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT review_item_ns_id_unique IF NOT EXISTS
FOR (n:ReviewItem) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT retention_policy_ns_id_unique IF NOT EXISTS
FOR (n:RetentionPolicy) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT duplicate_group_ns_id_unique IF NOT EXISTS
FOR (n:DuplicateGroup) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT hygiene_run_ns_id_unique IF NOT EXISTS
FOR (n:HygieneRun) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT namespace_health_report_ns_id_unique IF NOT EXISTS
FOR (n:NamespaceHealthReport) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT automation_job_ns_id_unique IF NOT EXISTS
FOR (n:AutomationJob) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT alert_event_ns_id_unique IF NOT EXISTS
FOR (n:AlertEvent) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT duplicate_merge_policy_ns_id_unique IF NOT EXISTS
FOR (n:DuplicateMergePolicy) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT retention_exception_ns_id_unique IF NOT EXISTS
FOR (n:RetentionException) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT promotion_decision_log_ns_id_unique IF NOT EXISTS
FOR (n:PromotionDecisionLog) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT retrieval_trace_ns_id_unique IF NOT EXISTS
FOR (n:RetrievalTrace) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT retrieval_trace_item_ns_id_unique IF NOT EXISTS
FOR (n:RetrievalTraceItem) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT review_analytics_snapshot_ns_id_unique IF NOT EXISTS
FOR (n:ReviewAnalyticsSnapshot) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT automation_run_history_ns_id_unique IF NOT EXISTS
FOR (n:AutomationRunHistory) REQUIRE (n.namespace, n.id) IS UNIQUE;

CREATE CONSTRAINT alert_policy_ns_id_unique IF NOT EXISTS
FOR (n:AlertPolicy) REQUIRE (n.namespace, n.id) IS UNIQUE;

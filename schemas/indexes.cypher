CREATE INDEX project_name_idx IF NOT EXISTS
FOR (n:Project) ON (n.name);

CREATE INDEX namespace_kind_idx IF NOT EXISTS
FOR (n:Namespace) ON (n.kind);

CREATE INDEX tool_name_idx IF NOT EXISTS
FOR (n:Tool) ON (n.name);

CREATE INDEX concept_name_idx IF NOT EXISTS
FOR (n:Concept) ON (n.name);

CREATE INDEX preference_name_idx IF NOT EXISTS
FOR (n:Preference) ON (n.name);

CREATE INDEX fact_project_idx IF NOT EXISTS
FOR (n:Fact) ON (n.project_id);

CREATE INDEX workflow_name_idx IF NOT EXISTS
FOR (n:Workflow) ON (n.name);

CREATE INDEX skill_name_idx IF NOT EXISTS
FOR (n:Skill) ON (n.name);

CREATE INDEX episode_timestamp_idx IF NOT EXISTS
FOR (n:Episode) ON (n.timestamp);

CREATE INDEX event_timestamp_idx IF NOT EXISTS
FOR (n:Event) ON (n.timestamp);

CREATE INDEX reflection_timestamp_idx IF NOT EXISTS
FOR (n:Reflection) ON (n.timestamp);

CREATE INDEX memory_block_type_idx IF NOT EXISTS
FOR (n:MemoryBlock) ON (n.block_type);

CREATE INDEX candidate_type_idx IF NOT EXISTS
FOR (n:PromotionCandidate) ON (n.candidate_type);

CREATE INDEX candidate_status_idx IF NOT EXISTS
FOR (n:PromotionCandidate) ON (n.status);

CREATE INDEX review_item_status_idx IF NOT EXISTS
FOR (n:ReviewItem) ON (n.status);

CREATE INDEX review_item_candidate_type_idx IF NOT EXISTS
FOR (n:ReviewItem) ON (n.candidate_type);

CREATE INDEX review_item_project_idx IF NOT EXISTS
FOR (n:ReviewItem) ON (n.project_id);

CREATE INDEX promotion_policy_scope_idx IF NOT EXISTS
FOR (n:PromotionPolicy) ON (n.scope_level);

CREATE INDEX promotion_policy_project_idx IF NOT EXISTS
FOR (n:PromotionPolicy) ON (n.project_id);

CREATE INDEX stale_score_idx IF NOT EXISTS
FOR (n:Episode) ON (n.stale_score);

CREATE INDEX archived_flag_idx IF NOT EXISTS
FOR (n:Episode) ON (n.archived);

CREATE INDEX duplicate_group_status_idx IF NOT EXISTS
FOR (n:DuplicateGroup) ON (n.status);

CREATE INDEX duplicate_hash_idx IF NOT EXISTS
FOR (n:Fact) ON (n.duplicate_hash);

CREATE INDEX retention_policy_label_idx IF NOT EXISTS
FOR (n:RetentionPolicy) ON (n.target_label);

CREATE INDEX hygiene_run_status_idx IF NOT EXISTS
FOR (n:HygieneRun) ON (n.status);

CREATE INDEX namespace_health_created_idx IF NOT EXISTS
FOR (n:NamespaceHealthReport) ON (n.created_at);

CREATE INDEX automation_job_type_idx IF NOT EXISTS
FOR (n:AutomationJob) ON (n.job_type);

CREATE INDEX automation_job_enabled_idx IF NOT EXISTS
FOR (n:AutomationJob) ON (n.enabled);

CREATE INDEX alert_event_status_idx IF NOT EXISTS
FOR (n:AlertEvent) ON (n.status);

CREATE INDEX alert_event_type_idx IF NOT EXISTS
FOR (n:AlertEvent) ON (n.alert_type);

CREATE INDEX duplicate_merge_policy_label_idx IF NOT EXISTS
FOR (n:DuplicateMergePolicy) ON (n.target_label);

CREATE INDEX retention_exception_node_idx IF NOT EXISTS
FOR (n:RetentionException) ON (n.node_id);

CREATE INDEX promotion_decision_status_idx IF NOT EXISTS
FOR (n:PromotionDecisionLog) ON (n.decision);

CREATE INDEX promotion_decision_candidate_type_idx IF NOT EXISTS
FOR (n:PromotionDecisionLog) ON (n.candidate_type);

CREATE INDEX retrieval_trace_created_idx IF NOT EXISTS
FOR (n:RetrievalTrace) ON (n.created_at);

CREATE INDEX retrieval_trace_item_rank_idx IF NOT EXISTS
FOR (n:RetrievalTraceItem) ON (n.rank);

CREATE INDEX automation_run_history_created_idx IF NOT EXISTS
FOR (n:AutomationRunHistory) ON (n.started_at);

CREATE INDEX alert_policy_type_idx IF NOT EXISTS
FOR (n:AlertPolicy) ON (n.alert_type);

CREATE INDEX alert_fingerprint_idx IF NOT EXISTS
FOR (n:AlertEvent) ON (n.fingerprint);

// Semantic Indexes
CREATE FULLTEXT INDEX memory_text_ft IF NOT EXISTS
FOR (n:MemoryBlock|Fact|Rule|Insight|Preference)
ON EACH [n.content, n.summary, n.name];

CREATE VECTOR INDEX memoryblock_embedding_idx IF NOT EXISTS
FOR (n:MemoryBlock) ON (n.embedding)
OPTIONS { indexConfig: {
  `vector.dimensions`: 128,
  `vector.similarity_function`: 'cosine'
} };

CREATE VECTOR INDEX fact_embedding_idx IF NOT EXISTS
FOR (n:Fact) ON (n.embedding)
OPTIONS { indexConfig: {
  `vector.dimensions`: 128,
  `vector.similarity_function`: 'cosine'
} };

CREATE VECTOR INDEX rule_embedding_idx IF NOT EXISTS
FOR (n:Rule) ON (n.embedding)
OPTIONS { indexConfig: {
  `vector.dimensions`: 128,
  `vector.similarity_function`: 'cosine'
} };

CREATE VECTOR INDEX insight_embedding_idx IF NOT EXISTS
FOR (n:Insight) ON (n.embedding)
OPTIONS { indexConfig: {
  `vector.dimensions`: 128,
  `vector.similarity_function`: 'cosine'
} };

CREATE VECTOR INDEX preference_embedding_idx IF NOT EXISTS
FOR (n:Preference) ON (n.embedding)
OPTIONS { indexConfig: {
  `vector.dimensions`: 128,
  `vector.similarity_function`: 'cosine'
} };

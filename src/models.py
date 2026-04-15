from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatIngestRequest(BaseModel):
    namespace: str = "global"
    project_id: str = "project_memory_graph_library"
    session_id: str
    episode_id: str
    messages: List[ChatMessage]
    summary: Optional[str] = None
    importance: float = Field(default=0.7, ge=0.0, le=1.0)
    recency_score: float = Field(default=0.8, ge=0.0, le=1.0)
    relevance_score: float = Field(default=0.8, ge=0.0, le=1.0)
    confidence_score: float = Field(default=0.8, ge=0.0, le=1.0)


class NamespaceCreateRequest(BaseModel):
    id: str
    kind: str = "project"
    description: Optional[str] = None
    parent_id: Optional[str] = "global"


class PromotionRequest(BaseModel):
    namespace: str
    episode_id: str
    auto_apply: bool = True


class PipelineRequest(BaseModel):
    namespace: str
    project_id: Optional[str] = None
    episode_id: str
    reflect_first: bool = True
    semantic_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    core_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class PolicyUpsertRequest(BaseModel):
    namespace: str
    id: str
    scope_level: str = "project"
    project_id: Optional[str] = None
    name: str
    semantic_threshold: float = Field(default=0.80, ge=0.0, le=1.0)
    core_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    auto_approve_high_confidence: bool = True
    require_human_review_for_core: bool = True
    enable_auto_apply: bool = True


class ReviewDecisionRequest(BaseModel):
    namespace: str
    review_item_id: str
    decision: str
    decided_by: str
    notes: Optional[str] = None


class MaintenanceRunRequest(BaseModel):
    namespace: str
    project_id: Optional[str] = None
    decay_window_days: int = Field(default=30, ge=1, le=3650)
    decay_weight: float = Field(default=0.5, ge=0.0, le=1.0)
    dry_run: bool = False
    resolve_duplicates: bool = True
    apply_retention: bool = True
    snapshot_health: bool = True


class DuplicateMergeRequest(BaseModel):
    namespace: str
    group_id: str
    mode: str = "soft"


class AutomationJobUpsertRequest(BaseModel):
    namespace: str
    id: str
    name: str
    job_type: str
    trigger_type: str = "interval"
    enabled: bool = True
    project_id: Optional[str] = None
    interval_minutes: Optional[int] = None
    cron_expr: Optional[str] = None
    decay_window_days: int = 30
    decay_weight: float = 0.5
    resolve_duplicates: bool = True
    apply_retention: bool = True
    snapshot_health: bool = True
    dry_run: bool = False
    sla_hours: int = 24
    node_growth_threshold: float = 0.35
    pending_review_growth_threshold: int = 5
    duplicate_growth_threshold: int = 2


class AlertAcknowledgeRequest(BaseModel):
    namespace: str
    alert_id: str
    acknowledged_by: str
    notes: Optional[str] = None


class AlertPolicyUpsertRequest(BaseModel):
    namespace: str
    id: str
    project_id: Optional[str] = None
    alert_type: str
    name: str
    dedupe_window_minutes: int = 60
    escalate_after_hours: int = 24
    escalate_severity: str = "critical"


class RetentionExceptionRequest(BaseModel):
    namespace: str
    node_id: str
    reason: str
    project_id: Optional[str] = None


class RetrievalResult(BaseModel):
    labels: List[str]
    id: str
    namespace: str
    project_id: Optional[str] = None
    memory_text: str
    memory_score: float
    score_breakdown: Dict[str, float] = Field(default_factory=dict)


class RetrievalResponse(BaseModel):
    trace_id: Optional[str] = None
    results: List[RetrievalResult]

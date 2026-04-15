from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
import os

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from src.alert_service import (
    acknowledge_alert,
    escalate_open_alerts,
    list_alert_policies,
    list_alerts,
    upsert_alert_policy,
)
from src.audit_service import get_promotion_decision, get_retrieval_trace
from src.automation_service import (
    execute_job_now,
    list_automation_history,
    list_automation_jobs,
    upsert_automation_job,
)
from src.bundle_service import export_bundle, import_bundle
from src.config import settings
from src.db import neo4j_client
from src.hygiene_service import find_duplicate_groups, merge_duplicate_group, run_hygiene
from src.metrics_service import get_graph_metrics, get_namespace_health
from src.models import (
    AlertAcknowledgeRequest,
    AlertPolicyUpsertRequest,
    AutomationJobUpsertRequest,
    ChatIngestRequest,
    DuplicateMergeRequest,
    MaintenanceRunRequest,
    NamespaceCreateRequest,
    PipelineRequest,
    PolicyUpsertRequest,
    PromotionRequest,
    RetentionExceptionRequest,
    RetrievalResponse,
    ReviewDecisionRequest,
)
from src.namespace_service import ensure_namespace, list_namespaces
from src.pipeline_service import process_episode_pipeline
from src.policy_service import list_policies, resolve_policy, upsert_policy
from src.promotion_service import apply_review_approved_candidate, promote_episode
from src.retention_service import list_retention_exceptions, upsert_retention_exception
from src.review_analytics_service import get_review_analytics, snapshot_review_analytics
from src.review_service import decide_review_item, list_review_items
from src.retrieval_service import get_memory_candidates_with_trace
from src.scheduler_service import reload_scheduler, scheduler_status, start_scheduler, stop_scheduler
from ingestion.chat_to_episode import ingest_chat_to_episode
from src.reflection_service import reflect_on_episode


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
TEMPLATES_DIR = UI_DIR / "templates"
STATIC_DIR = UI_DIR / "static"

tags_metadata = [
    {"name": "system", "description": "Health, config, docs, and operator-facing system endpoints."},
    {"name": "namespaces", "description": "Namespace and project scope management."},
    {"name": "memory", "description": "Ingestion, reflection, promotion, retrieval, and explainability."},
    {"name": "maintenance", "description": "Hygiene, duplicate handling, and retention operations."},
    {"name": "automation", "description": "Scheduled job configuration and run history."},
    {"name": "alerts", "description": "Alert policies, alert events, dedupe, and escalation."},
    {"name": "analytics", "description": "Review analytics and operational metrics."},
    {"name": "bundles", "description": "Portable export/import bundles for namespace and project data."},
]

FEATURE_HIGHLIGHTS = [
    {
        "title": "Hybrid retrieval",
        "body": "Blend semantic vectors, keyword recall, and graph structure to rank memory with more control than a plain vector store.",
    },
    {
        "title": "Scoped memory",
        "body": "Isolate memory by namespace and project so multi-agent systems can share the right context without contaminating adjacent work.",
    },
    {
        "title": "Operational hygiene",
        "body": "Run decay, retention, duplicate cleanup, alerting, and scheduled maintenance before your memory graph turns into a junk drawer.",
    },
    {
        "title": "Explainability",
        "body": "Inspect retrieval traces and promotion decisions so you can debug why a memory was surfaced or persisted.",
    },
]

USE_CASES = [
    "Coding agents that need durable repo and user context",
    "Chat assistants that should remember preferences without bloating prompts",
    "Multi-agent orchestrators coordinating tasks, tools, and outcomes",
    "Internal copilots that need governed long-term memory instead of ad hoc notes",
]

QUICKSTART_STEPS = [
    "Create a local environment and install the package with `pip install -e .[dev]`.",
    "Copy `.env.example` to `.env` and adjust Neo4j or embeddings settings if needed.",
    "Start Neo4j with `docker compose up -d neo4j` and then run `mgl load-graph`.",
    "Launch the API with `uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload`.",
]


from src.bootstrap_service import full_bootstrap

@asynccontextmanager
async def lifespan(app: FastAPI):
    neo4j_client.verify_connectivity()
    # Ensure schema is initialized
    full_bootstrap(seeds=os.getenv("BOOTSTRAP_SEEDS", "false").lower() == "true")
    if settings.enable_automation_scheduler:
        start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="Memory Graph Library API",
    version="1.0.0",
    summary="Reusable graph-native memory infrastructure for AI agent systems.",
    description="Memory Graph Library exposes ingestion, reflection, promotion, retrieval, governance, hygiene, and operator tooling for graph-based memory systems.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=HTMLResponse, tags=["system"], summary="Product overview")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "features": FEATURE_HIGHLIGHTS,
            "use_cases": USE_CASES,
            "quickstart_steps": QUICKSTART_STEPS,
        },
    )


@app.get("/health", tags=["system"], summary="Service health check")
def health() -> dict:
    return {"status": "ok"}


@app.get("/config", tags=["system"], summary="Get application configuration")
def get_config() -> dict:
    return {
        "default_namespace": settings.default_namespace,
        "default_project_id": settings.default_project_id,
        "neo4j_database": settings.neo4j_database,
        "automation_scheduler_enabled": settings.enable_automation_scheduler,
    }


@app.get("/dashboard", response_class=HTMLResponse, tags=["system"], summary="Operator dashboard")
def dashboard(request: Request):
    metrics = get_graph_metrics()
    scheduler = scheduler_status()
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"metrics": metrics, "scheduler": scheduler},
    )


@app.get("/metrics", tags=["analytics"], summary="Global operator metrics")
def metrics() -> dict:
    payload = get_graph_metrics()
    payload["scheduler"] = scheduler_status()
    return payload


@app.get("/bundle/export", tags=["bundles"], summary="Export a namespace or project bundle")
def bundle_export(
    namespace: str = Query(...),
    project_id: str | None = Query(default=None),
) -> dict:
    return export_bundle(namespace=namespace, project_id=project_id)


@app.post("/bundle/import", tags=["bundles"], summary="Import a previously exported bundle")
def bundle_import(payload: dict) -> dict:
    return import_bundle(bundle=payload)


@app.get("/maintenance/health", tags=["maintenance"], summary="Get namespace health report")
def maintenance_health(namespace: str = Query(...)) -> dict:
    return get_namespace_health(namespace=namespace)


@app.post("/maintenance/run", tags=["maintenance"], summary="Run hygiene maintenance checks")
def maintenance_run(payload: MaintenanceRunRequest) -> dict:
    return run_hygiene(
        namespace=payload.namespace,
        project_id=payload.project_id,
        decay_window_days=payload.decay_window_days,
        decay_weight=payload.decay_weight,
        dry_run=payload.dry_run,
        resolve_duplicates=payload.resolve_duplicates,
        apply_retention_rules=payload.apply_retention,
        snapshot_health=payload.snapshot_health,
    )


@app.post("/maintenance/duplicates/find", tags=["maintenance"], summary="Find duplicate groups")
def maintenance_duplicates_find(
    namespace: str = Query(...),
    project_id: str | None = Query(default=None),
) -> dict:
    return find_duplicate_groups(namespace=namespace, project_id=project_id, persist=True)


@app.post("/maintenance/duplicates/merge", tags=["maintenance"], summary="Merge a duplicate group")
def maintenance_duplicates_merge(payload: DuplicateMergeRequest) -> dict:
    if payload.mode not in {"soft", "hard"}:
        raise HTTPException(status_code=400, detail="mode must be soft or hard")
    try:
        return merge_duplicate_group(
            namespace=payload.namespace,
            group_id=payload.group_id,
            mode=payload.mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/automation/status", tags=["automation"], summary="Check scheduler status")
def automation_status() -> dict:
    return scheduler_status()


@app.post("/automation/start", tags=["automation"], summary="Start scheduler")
def automation_start() -> dict:
    return start_scheduler()


@app.post("/automation/stop", tags=["automation"], summary="Stop scheduler")
def automation_stop() -> dict:
    return stop_scheduler()


@app.post("/automation/reload", tags=["automation"], summary="Reload scheduled jobs")
def automation_reload() -> dict:
    return reload_scheduler()


@app.get("/automation/jobs", tags=["automation"], summary="List automation jobs")
def automation_jobs(namespace: str | None = Query(default=None)) -> list[dict]:
    return list_automation_jobs(namespace=namespace)


@app.get("/automation/history", tags=["automation"], summary="List automation run history")
def automation_history(namespace: str = Query(...)) -> list[dict]:
    return list_automation_history(namespace=namespace)


@app.post("/automation/jobs", tags=["automation"], summary="Create or update an automation job")
def automation_job_upsert(payload: AutomationJobUpsertRequest) -> dict:
    result = upsert_automation_job(
        namespace=payload.namespace,
        job_id=payload.id,
        name=payload.name,
        job_type=payload.job_type,
        trigger_type=payload.trigger_type,
        enabled=payload.enabled,
        project_id=payload.project_id,
        interval_minutes=payload.interval_minutes,
        cron_expr=payload.cron_expr,
        decay_window_days=payload.decay_window_days,
        decay_weight=payload.decay_weight,
        resolve_duplicates=payload.resolve_duplicates,
        apply_retention=payload.apply_retention,
        snapshot_health=payload.snapshot_health,
        dry_run=payload.dry_run,
        sla_hours=payload.sla_hours,
        node_growth_threshold=payload.node_growth_threshold,
        pending_review_growth_threshold=payload.pending_review_growth_threshold,
        duplicate_growth_threshold=payload.duplicate_growth_threshold,
    )
    reload_scheduler()
    return result


@app.post("/automation/jobs/run/{job_id}", tags=["automation"], summary="Run an automation job manually")
def automation_run_job(
    job_id: str,
    namespace: str = Query(...),
) -> dict:
    try:
        return execute_job_now(namespace=namespace, job_id=job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/alerts", tags=["alerts"], summary="List alerting events")
def alerts(
    namespace: str = Query(...),
    status: str | None = Query(default="open"),
) -> list[dict]:
    return list_alerts(namespace=namespace, status=status)


@app.get("/alerts/policies", tags=["alerts"], summary="List alert policies")
def alert_policies(namespace: str | None = Query(default=None)) -> list[dict]:
    return list_alert_policies(namespace=namespace)


@app.post("/alerts/policies", tags=["alerts"], summary="Create or update an alert policy")
def alert_policy_upsert(payload: AlertPolicyUpsertRequest) -> dict:
    return upsert_alert_policy(
        namespace=payload.namespace,
        policy_id=payload.id,
        project_id=payload.project_id,
        alert_type=payload.alert_type,
        name=payload.name,
        dedupe_window_minutes=payload.dedupe_window_minutes,
        escalate_after_hours=payload.escalate_after_hours,
        escalate_severity=payload.escalate_severity,
    )


@app.post("/alerts/ack", tags=["alerts"], summary="Acknowledge an alert")
def alerts_ack(payload: AlertAcknowledgeRequest) -> dict:
    try:
        return acknowledge_alert(
            namespace=payload.namespace,
            alert_id=payload.alert_id,
            acknowledged_by=payload.acknowledged_by,
            notes=payload.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/alerts/escalate", tags=["alerts"], summary="Run escalation rules on open alerts")
def alerts_escalate(
    namespace: str = Query(...),
    project_id: str | None = Query(default=None),
) -> dict:
    return escalate_open_alerts(namespace=namespace, project_id=project_id)


@app.get("/retention/exceptions", tags=["maintenance"], summary="List retention exceptions")
def retention_exceptions(namespace: str = Query(...)) -> list[dict]:
    return list_retention_exceptions(namespace=namespace)


@app.post("/retention/exempt", tags=["maintenance"], summary="Create a retention exception")
def retention_exempt(payload: RetentionExceptionRequest) -> dict:
    try:
        return upsert_retention_exception(
            namespace=payload.namespace,
            node_id=payload.node_id,
            reason=payload.reason,
            project_id=payload.project_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/namespaces", tags=["namespaces"], summary="List existing namespaces")
def get_namespaces() -> list[dict]:
    return list_namespaces()


@app.post("/namespaces", tags=["namespaces"], summary="Create a namespace")
def create_namespace(payload: NamespaceCreateRequest) -> dict:
    ensure_namespace(
        namespace_id=payload.id,
        kind=payload.kind,
        description=payload.description,
        parent_id=payload.parent_id,
    )
    return {"status": "created", "namespace": payload.id}


@app.get("/policies", tags=["namespaces"], summary="List promotion policies")
def policies() -> list[dict]:
    return list_policies()


@app.get("/policies/resolve", tags=["namespaces"], summary="Resolve effective promotion policy")
def policy_resolve(
    namespace: str = Query(...),
    project_id: str | None = Query(default=None),
) -> dict:
    return resolve_policy(namespace=namespace, project_id=project_id)


@app.post("/policies", tags=["namespaces"], summary="Create or update a policy")
def policy_upsert(payload: PolicyUpsertRequest) -> dict:
    return upsert_policy(
        namespace=payload.namespace,
        policy_id=payload.id,
        scope_level=payload.scope_level,
        project_id=payload.project_id,
        name=payload.name,
        semantic_threshold=payload.semantic_threshold,
        core_threshold=payload.core_threshold,
        auto_approve_high_confidence=payload.auto_approve_high_confidence,
        require_human_review_for_core=payload.require_human_review_for_core,
        enable_auto_apply=payload.enable_auto_apply,
    )


@app.get("/reviews", tags=["maintenance"], summary="List review items")
def reviews(
    namespace: str = Query(...),
    status: str = Query(default="pending"),
) -> list[dict]:
    return list_review_items(namespace=namespace, status=status)


@app.get("/analytics/reviews", tags=["analytics"], summary="Get review queue analytics")
def review_analytics(namespace: str = Query(...)) -> dict:
    return get_review_analytics(namespace=namespace)


@app.post("/analytics/reviews/snapshot", tags=["analytics"], summary="Snapshot review queue analytics")
def review_analytics_snapshot(namespace: str = Query(...)) -> dict:
    return snapshot_review_analytics(namespace=namespace)


@app.get("/explain/retrieval/{trace_id}", tags=["memory"], summary="Get retrieval trace details")
def explain_retrieval(trace_id: str, namespace: str = Query(...)) -> dict:
    try:
        return get_retrieval_trace(namespace=namespace, trace_id=trace_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/explain/promotion/{decision_id}", tags=["memory"], summary="Get promotion decision details")
def explain_promotion(decision_id: str, namespace: str = Query(...)) -> dict:
    try:
        return get_promotion_decision(namespace=namespace, decision_id=decision_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/reviews/decision", tags=["maintenance"], summary="Approve or reject a review item")
def review_decision(payload: ReviewDecisionRequest) -> dict:
    if payload.decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="decision must be approved or rejected")

    item = decide_review_item(
        namespace=payload.namespace,
        review_item_id=payload.review_item_id,
        decision=payload.decision,
        decided_by=payload.decided_by,
        notes=payload.notes,
    )

    if payload.decision == "approved":
        apply_review_approved_candidate(namespace=payload.namespace, candidate_id=item["candidate_id"])

    return {"status": payload.decision, "review_item_id": payload.review_item_id}


@app.post("/ingest/chat", tags=["memory"], summary="Ingest chat into episodic memory")
def ingest_chat(payload: ChatIngestRequest) -> dict:
    ingest_chat_to_episode(payload)
    return {
        "status": "ingested",
        "namespace": payload.namespace,
        "project_id": payload.project_id,
        "episode_id": payload.episode_id,
    }


@app.post("/reflect/{episode_id}", tags=["memory"], summary="Run consolidation on an episode")
def reflect_episode(
    episode_id: str,
    namespace: str = Query(default=settings.default_namespace),
) -> dict:
    try:
        reflect_on_episode(namespace=namespace, episode_id=episode_id)
        return {"status": "reflected", "namespace": namespace, "episode_id": episode_id}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/promote", tags=["memory"], summary="Generate promotion candidates from an episode")
def promote(payload: PromotionRequest) -> dict:
    try:
        return promote_episode(
            namespace=payload.namespace,
            episode_id=payload.episode_id,
            auto_apply=payload.auto_apply,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/pipeline/episode", tags=["memory"], summary="Run full memory pipeline for an episode")
def pipeline_episode(payload: PipelineRequest) -> dict:
    try:
        return process_episode_pipeline(
            namespace=payload.namespace,
            episode_id=payload.episode_id,
            reflect_first=payload.reflect_first,
            semantic_threshold=payload.semantic_threshold,
            core_threshold=payload.core_threshold,
            project_id=payload.project_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/retrieve", response_model=RetrievalResponse, tags=["memory"], summary="Search memory graph")
def retrieve(
    namespace: str = Query(default=settings.default_namespace),
    project_id: str | None = Query(default=settings.default_project_id),
    query_text: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> RetrievalResponse:
    trace_id, results = get_memory_candidates_with_trace(
        namespace=namespace,
        project_id=project_id,
        query_text=query_text,
        limit=limit,
    )
    return RetrievalResponse(trace_id=trace_id, results=results)


@app.get("/session/history", tags=["memory"], summary="Get recent session history")
def session_history(
    namespace: str = Query(default=settings.default_namespace),
    session_id: str = Query(..., description="Conversation/session id"),
    project_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=200),
) -> dict:
    """
    Returns the most recent Event nodes for a given Session (conversation_id).
    This is used to hydrate short-term context after restarts.
    """
    with neo4j_client.session() as neo_session:
        rows = neo_session.run(
            """
            MATCH (s:Session {namespace: $namespace, id: $session_id})-[:PART_OF]->(e:Episode)
            WHERE
              $project_id IS NULL
              OR e.project_id = $project_id
            OPTIONAL MATCH (e)-[:CONTAINS_EVENT]->(ev:Event)
            WITH ev, e
            ORDER BY ev.timestamp DESC
            LIMIT $limit
            RETURN ev.type AS role, ev.summary AS content, e.id AS episode_id
            """,
            namespace=namespace,
            session_id=session_id,
            project_id=project_id,
            limit=limit,
        )
        items = []
        for row in rows:
            if row.get("role") is None:
                continue
            items.append(
                {
                    "role": row["role"],
                    "content": (row["content"] or "").strip(),
                    "episode_id": row["episode_id"],
                }
            )
    return {
        "namespace": namespace,
        "session_id": session_id,
        "project_id": project_id,
        "limit": limit,
        "items": items,
    }

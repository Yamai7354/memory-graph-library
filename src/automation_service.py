from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from src.alert_service import create_namespace_drift_alerts, create_review_sla_alerts, escalate_open_alerts
from src.db import neo4j_client
from src.hygiene_service import run_hygiene


def _slug(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def upsert_automation_job(
    namespace: str,
    job_id: str,
    name: str,
    job_type: str,
    trigger_type: str,
    enabled: bool,
    project_id: Optional[str] = None,
    interval_minutes: Optional[int] = None,
    cron_expr: Optional[str] = None,
    decay_window_days: int = 30,
    decay_weight: float = 0.5,
    resolve_duplicates: bool = True,
    apply_retention: bool = True,
    snapshot_health: bool = True,
    dry_run: bool = False,
    sla_hours: int = 24,
    node_growth_threshold: float = 0.35,
    pending_review_growth_threshold: int = 5,
    duplicate_growth_threshold: int = 2,
) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MERGE (j:AutomationJob {namespace: $namespace, id: $job_id})
        SET j.name = $name,
            j.job_type = $job_type,
            j.trigger_type = $trigger_type,
            j.enabled = $enabled,
            j.project_id = coalesce($project_id, "global"),
            j.interval_minutes = $interval_minutes,
            j.cron_expr = $cron_expr,
            j.decay_window_days = $decay_window_days,
            j.decay_weight = $decay_weight,
            j.resolve_duplicates = $resolve_duplicates,
            j.apply_retention = $apply_retention,
            j.snapshot_health = $snapshot_health,
            j.dry_run = $dry_run,
            j.sla_hours = $sla_hours,
            j.node_growth_threshold = $node_growth_threshold,
            j.pending_review_growth_threshold = $pending_review_growth_threshold,
            j.duplicate_growth_threshold = $duplicate_growth_threshold
        RETURN j.id AS id, j.name AS name, j.job_type AS job_type, j.trigger_type AS trigger_type, j.enabled AS enabled
        """,
        namespace=namespace,
        job_id=job_id,
        name=name,
        job_type=job_type,
        trigger_type=trigger_type,
        enabled=enabled,
        project_id=project_id,
        interval_minutes=interval_minutes,
        cron_expr=cron_expr,
        decay_window_days=decay_window_days,
        decay_weight=decay_weight,
        resolve_duplicates=resolve_duplicates,
        apply_retention=apply_retention,
        snapshot_health=snapshot_health,
        dry_run=dry_run,
        sla_hours=sla_hours,
        node_growth_threshold=node_growth_threshold,
        pending_review_growth_threshold=pending_review_growth_threshold,
        duplicate_growth_threshold=duplicate_growth_threshold,
    )
    return dict(records[0])


def list_automation_jobs(namespace: Optional[str] = None) -> List[Dict[str, Any]]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (j:AutomationJob)
        WHERE $namespace IS NULL OR j.namespace = $namespace
        RETURN j.namespace AS namespace,
               j.id AS id,
               j.name AS name,
               j.job_type AS job_type,
               j.trigger_type AS trigger_type,
               j.enabled AS enabled,
               j.project_id AS project_id,
               j.interval_minutes AS interval_minutes,
               j.cron_expr AS cron_expr
        ORDER BY j.namespace, j.id
        """,
        namespace=namespace,
    )
    return [dict(r) for r in records]


def get_automation_job(namespace: str, job_id: str) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (j:AutomationJob {namespace: $namespace, id: $job_id})
        RETURN j
        LIMIT 1
        """,
        namespace=namespace,
        job_id=job_id,
    )
    if not records:
        raise ValueError(f"Automation job not found: {namespace}/{job_id}")
    return dict(records[0]["j"])


def build_trigger(job: Dict[str, Any]):
    trigger_type = job.get("trigger_type")
    if trigger_type == "cron":
        return CronTrigger.from_crontab(job["cron_expr"])
    return IntervalTrigger(minutes=int(job.get("interval_minutes") or 60))


def _record_automation_history(
    namespace: str,
    job_id: str,
    job_type: str,
    project_id: Optional[str],
    status: str,
    summary_payload: Dict[str, Any],
    started_at: str,
) -> str:
    history_id = f"auto_run_{_slug('|'.join([namespace, job_id, started_at]))}"

    neo4j_client.execute_query(
        """
        MERGE (h:AutomationRunHistory {namespace: $namespace, id: $history_id})
        SET h.job_id = $job_id,
            h.job_type = $job_type,
            h.project_id = coalesce($project_id, "global"),
            h.status = $status,
            h.started_at = datetime($started_at),
            h.finished_at = datetime($finished_at),
            h.summary_payload = $summary_payload
        """,
        namespace=namespace,
        history_id=history_id,
        job_id=job_id,
        job_type=job_type,
        project_id=project_id,
        status=status,
        started_at=started_at,
        finished_at=datetime.now(timezone.utc).isoformat(),
        summary_payload=json.dumps(summary_payload),
    )
    return history_id


def list_automation_history(namespace: str) -> List[Dict[str, Any]]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (h:AutomationRunHistory {namespace: $namespace})
        RETURN h.id AS id,
               h.job_id AS job_id,
               h.job_type AS job_type,
               h.project_id AS project_id,
               h.status AS status,
               h.started_at AS started_at,
               h.finished_at AS finished_at,
               h.summary_payload AS summary_payload
        ORDER BY h.started_at DESC
        LIMIT 50
        """,
        namespace=namespace,
    )
    return [
        {**dict(r), "summary_payload": json.loads(r["summary_payload"]) if r["summary_payload"] else {}}
        for r in records
    ]


def execute_job_now(namespace: str, job_id: str) -> Dict[str, Any]:
    job = get_automation_job(namespace=namespace, job_id=job_id)
    job_type = job["job_type"]
    project_id = job.get("project_id")
    started_at = datetime.now(timezone.utc).isoformat()

    if job_type == "maintenance":
        result = run_hygiene(
            namespace=namespace,
            project_id=project_id,
            decay_window_days=int(job.get("decay_window_days") or 30),
            decay_weight=float(job.get("decay_weight") or 0.5),
            dry_run=bool(job.get("dry_run", False)),
            resolve_duplicates=bool(job.get("resolve_duplicates", True)),
            apply_retention_rules=bool(job.get("apply_retention", True)),
            snapshot_health=bool(job.get("snapshot_health", True)),
        )
    elif job_type == "review_sla":
        result = create_review_sla_alerts(
            namespace=namespace,
            project_id=project_id,
            sla_hours=int(job.get("sla_hours") or 24),
        )
    elif job_type == "drift_snapshot":
        result = create_namespace_drift_alerts(
            namespace=namespace,
            project_id=project_id,
            node_growth_threshold=float(job.get("node_growth_threshold") or 0.35),
            pending_review_growth_threshold=int(job.get("pending_review_growth_threshold") or 5),
            duplicate_growth_threshold=int(job.get("duplicate_growth_threshold") or 2),
        )
    elif job_type == "alert_escalation":
        result = escalate_open_alerts(
            namespace=namespace,
            project_id=project_id,
        )
    else:
        raise ValueError(f"Unsupported automation job type: {job_type}")

    history_id = _record_automation_history(
        namespace=namespace,
        job_id=job_id,
        job_type=job_type,
        project_id=project_id,
        status="completed",
        summary_payload=result,
        started_at=started_at,
    )

    return {"history_id": history_id, **result}

from __future__ import annotations

from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.automation_service import build_trigger, execute_job_now, list_automation_jobs
from src.config import settings


_scheduler: Optional[AsyncIOScheduler] = None


def _job_wrapper(namespace: str, job_id: str):
    return execute_job_now(namespace=namespace, job_id=job_id)


def bootstrap_jobs(scheduler: AsyncIOScheduler) -> int:
    jobs = list_automation_jobs()
    loaded = 0

    for job in jobs:
        if not job.get("enabled", True):
            continue

        trigger = build_trigger(job)
        scheduler.add_job(
            _job_wrapper,
            trigger=trigger,
            id=f"{job['namespace']}::{job['id']}",
            replace_existing=True,
            kwargs={"namespace": job["namespace"], "job_id": job["id"]},
        )
        loaded += 1

    return loaded


def start_scheduler() -> dict:
    global _scheduler

    if _scheduler is not None:
        return {"running": True, "jobs_loaded": len(_scheduler.get_jobs())}

    _scheduler = AsyncIOScheduler(timezone=settings.scheduler_timezone)
    loaded = bootstrap_jobs(_scheduler)
    _scheduler.start()

    return {"running": True, "jobs_loaded": loaded}


def stop_scheduler() -> dict:
    global _scheduler

    if _scheduler is None:
        return {"running": False, "jobs_loaded": 0}

    _scheduler.shutdown(wait=False)
    _scheduler = None
    return {"running": False, "jobs_loaded": 0}


def scheduler_status() -> dict:
    global _scheduler
    if _scheduler is None:
        return {"enabled": settings.enable_automation_scheduler, "running": False, "jobs_loaded": 0}
    return {
        "enabled": settings.enable_automation_scheduler,
        "running": True,
        "jobs_loaded": len(_scheduler.get_jobs()),
    }


def reload_scheduler() -> dict:
    global _scheduler
    if _scheduler is None:
        return start_scheduler()

    for job in list(_scheduler.get_jobs()):
        _scheduler.remove_job(job.id)

    loaded = bootstrap_jobs(_scheduler)
    return {"running": True, "jobs_loaded": loaded}

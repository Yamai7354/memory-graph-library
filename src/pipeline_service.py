from __future__ import annotations

from src.policy_service import resolve_policy
from src.promotion_service import (
    apply_promotion_candidates,
    generate_promotion_candidates,
)
from src.reflection_service import reflect_on_episode


def process_episode_pipeline(
    namespace: str,
    episode_id: str,
    reflect_first: bool = True,
    semantic_threshold: float | None = None,
    core_threshold: float | None = None,
    project_id: str | None = None,
) -> dict:
    policy = resolve_policy(namespace=namespace, project_id=project_id)

    semantic_threshold = semantic_threshold if semantic_threshold is not None else float(policy["semantic_threshold"])
    core_threshold = core_threshold if core_threshold is not None else float(policy["core_threshold"])
    require_human_review_for_core = bool(policy.get("require_human_review_for_core", True))
    enable_auto_apply = bool(policy.get("enable_auto_apply", True))

    if reflect_first:
        reflect_on_episode(namespace=namespace, episode_id=episode_id)

    generated = generate_promotion_candidates(namespace=namespace, episode_id=episode_id)
    batch_id = generated["batch_id"]

    if not enable_auto_apply:
        return {
            "namespace": namespace,
            "episode_id": episode_id,
            "batch_id": batch_id,
            "generated_candidate_count": generated["candidate_count"],
            "applied_count": 0,
            "core_applied_count": 0,
            "semantic_applied_count": 0,
            "needs_review_count": generated["candidate_count"],
            "policy_name": policy.get("name", "unknown"),
        }

    core_result = apply_promotion_candidates(
        namespace=namespace,
        batch_id=batch_id,
        min_confidence=core_threshold,
        allowed_types=["core"],
        require_review_for_types=["core"] if require_human_review_for_core else [],
    )

    semantic_result = apply_promotion_candidates(
        namespace=namespace,
        batch_id=batch_id,
        min_confidence=semantic_threshold,
        allowed_types=["fact", "preference", "rule"],
        require_review_for_types=[],
    )

    return {
        "namespace": namespace,
        "episode_id": episode_id,
        "batch_id": batch_id,
        "generated_candidate_count": generated["candidate_count"],
        "applied_count": core_result["applied_count"] + semantic_result["applied_count"],
        "core_applied_count": core_result["applied_count"],
        "semantic_applied_count": semantic_result["applied_count"],
        "needs_review_count": core_result["needs_review_count"] + semantic_result["needs_review_count"],
        "policy_name": policy.get("name", "unknown"),
        "semantic_threshold": semantic_threshold,
        "core_threshold": core_threshold,
    }

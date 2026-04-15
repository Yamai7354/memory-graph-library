from __future__ import annotations

from typing import Any, Dict, Optional

from src.db import neo4j_client


DEFAULT_POLICY = {
    "semantic_threshold": 0.80,
    "core_threshold": 0.85,
    "auto_approve_high_confidence": True,
    "require_human_review_for_core": True,
    "enable_auto_apply": True,
    "scope_level": "fallback",
    "name": "Fallback Policy",
    "project_id": "global",
}


def upsert_policy(
    namespace: str,
    policy_id: str,
    scope_level: str,
    name: str,
    semantic_threshold: float,
    core_threshold: float,
    auto_approve_high_confidence: bool,
    require_human_review_for_core: bool,
    enable_auto_apply: bool,
    project_id: Optional[str] = None,
) -> Dict[str, Any]:
    records, _, _ = neo4j_client.execute_query(
        """
        MERGE (p:PromotionPolicy {namespace: $namespace, id: $policy_id})
        SET p.scope_level = $scope_level,
            p.project_id = coalesce($project_id, "global"),
            p.name = $name,
            p.semantic_threshold = $semantic_threshold,
            p.core_threshold = $core_threshold,
            p.auto_approve_high_confidence = $auto_approve_high_confidence,
            p.require_human_review_for_core = $require_human_review_for_core,
            p.enable_auto_apply = $enable_auto_apply
        RETURN p.namespace AS namespace,
               p.id AS id,
               p.scope_level AS scope_level,
               p.project_id AS project_id,
               p.name AS name,
               p.semantic_threshold AS semantic_threshold,
               p.core_threshold AS core_threshold,
               p.auto_approve_high_confidence AS auto_approve_high_confidence,
               p.require_human_review_for_core AS require_human_review_for_core,
               p.enable_auto_apply AS enable_auto_apply
        """,
        namespace=namespace,
        policy_id=policy_id,
        scope_level=scope_level,
        project_id=project_id,
        name=name,
        semantic_threshold=semantic_threshold,
        core_threshold=core_threshold,
        auto_approve_high_confidence=auto_approve_high_confidence,
        require_human_review_for_core=require_human_review_for_core,
        enable_auto_apply=enable_auto_apply,
    )
    return dict(records[0])


def resolve_policy(namespace: str, project_id: Optional[str] = None) -> Dict[str, Any]:
    if project_id:
        records, _, _ = neo4j_client.execute_query(
            """
            MATCH (p:PromotionPolicy {namespace: $namespace, scope_level: "project", project_id: $project_id})
            RETURN p
            LIMIT 1
            """,
            namespace=namespace,
            project_id=project_id,
        )
        if records:
            node = records[0]["p"]
            return dict(node)

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (p:PromotionPolicy {namespace: $namespace})
        WHERE p.scope_level IN ["namespace", "project"]
        RETURN p
        ORDER BY CASE p.scope_level WHEN "project" THEN 0 WHEN "namespace" THEN 1 ELSE 2 END
        LIMIT 1
        """,
        namespace=namespace,
    )
    if records:
        return dict(records[0]["p"])

    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (p:PromotionPolicy {namespace: "global", scope_level: "global"})
        RETURN p
        LIMIT 1
        """
    )
    if records:
        return dict(records[0]["p"])

    return DEFAULT_POLICY.copy()


def list_policies() -> list[dict]:
    records, _, _ = neo4j_client.execute_query(
        """
        MATCH (p:PromotionPolicy)
        RETURN p.namespace AS namespace,
               p.id AS id,
               p.scope_level AS scope_level,
               p.project_id AS project_id,
               p.name AS name,
               p.semantic_threshold AS semantic_threshold,
               p.core_threshold AS core_threshold,
               p.auto_approve_high_confidence AS auto_approve_high_confidence,
               p.require_human_review_for_core AS require_human_review_for_core,
               p.enable_auto_apply AS enable_auto_apply
        ORDER BY p.namespace, p.id
        """
    )
    return [dict(r) for r in records]

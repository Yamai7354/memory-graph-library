from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "memorygraphdev")
    neo4j_database: str = os.getenv("NEO4J_DATABASE", "neo4j")

    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8080"))

    default_namespace: str = os.getenv("DEFAULT_NAMESPACE", "global")
    default_project_id: str = os.getenv("DEFAULT_PROJECT_ID", "project_memory_graph_library")

    neo4j_connect_retries: int = int(os.getenv("NEO4J_CONNECT_RETRIES", "20"))
    neo4j_connect_delay_seconds: int = int(os.getenv("NEO4J_CONNECT_DELAY_SECONDS", "2"))
    enable_automation_scheduler: bool = os.getenv("ENABLE_AUTOMATION_SCHEDULER", "true").lower() == "true"
    scheduler_timezone: str = os.getenv("SCHEDULER_TIMEZONE", "UTC")


settings = Settings()

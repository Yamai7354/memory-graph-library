from __future__ import annotations

import time
from contextlib import contextmanager
from neo4j import GraphDatabase, Driver
from src.config import settings


class Neo4jClient:
    def __init__(self) -> None:
        self.driver: Driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        self.database = settings.neo4j_database

    def verify_connectivity(self) -> None:
        last_error: Exception | None = None
        for attempt in range(1, settings.neo4j_connect_retries + 1):
            try:
                self.driver.verify_connectivity()
                return
            except Exception as exc:
                last_error = exc
                print(f"[neo4j] connectivity attempt {attempt} failed: {exc}")
                time.sleep(settings.neo4j_connect_delay_seconds)

        if last_error:
            raise last_error

    def execute_query(self, query: str, **params):
        records, summary, keys = self.driver.execute_query(
            query,
            database_=self.database,
            **params,
        )
        # Convert Neo4j-specific types to Python-standard types for Pydantic/FastAPI compatibility
        converted_records = [self._convert_record(r) for r in records]
        return converted_records, summary, keys

    def _convert_record(self, record):
        return {key: self._convert_value(record[key]) for key in record.keys()}

    def _convert_value(self, value):
        from neo4j.time import DateTime
        if isinstance(value, DateTime):
            return value.to_native()
        if isinstance(value, list):
            return [self._convert_value(v) for v in value]
        if isinstance(value, dict):
            return {k: self._convert_value(v) for k, v in value.items()}
        return value

    def close(self) -> None:
        self.driver.close()

    @contextmanager
    def session(self):
        session = self.driver.session(database=self.database)
        try:
            yield session
        finally:
            session.close()


neo4j_client = Neo4jClient()

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api import app
from src.db import neo4j_client


TEST_NAMESPACES = [
    "test_suite",
    "test_suite_beta",
    "test_suite_gamma",
]


def purge_namespace(namespace_id: str) -> None:
    neo4j_client.execute_query(
        """
        MATCH (n {namespace: $namespace})
        DETACH DELETE n
        """,
        namespace=namespace_id,
    )
    neo4j_client.execute_query(
        """
        MATCH (ns:Namespace {id: $namespace})
        DETACH DELETE ns
        """,
        namespace=namespace_id,
    )


@pytest.fixture(scope="session", autouse=True)
def verify_db():
    neo4j_client.verify_connectivity()
    yield


@pytest.fixture()
def client():
    for ns in TEST_NAMESPACES:
        purge_namespace(ns)

    with TestClient(app) as test_client:
        yield test_client

    for ns in TEST_NAMESPACES:
        purge_namespace(ns)

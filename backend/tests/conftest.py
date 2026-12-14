"""Shared pytest fixtures.

Environment variables are set before importing the app so settings never
require a real `.env` file during tests.
"""

import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://atlas:test@localhost:5432/atlas_test",
)

from app.core.config import Settings  # noqa: E402
from app.core.loop import install_selector_policy  # noqa: E402
from app.main import create_app  # noqa: E402

install_selector_policy()


@pytest.fixture
def client() -> TestClient:
    """Return a test client bound to an isolated app instance."""

    settings = Settings(
        environment="test",
        database_url="postgresql+psycopg://atlas:test@localhost:5432/atlas_test",
        frontend_origin="http://localhost:5173",
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client

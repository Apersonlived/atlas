"""Bootstrap account boundary tests.

Milestone 1 has no login flow, so every request resolves the bootstrap account
by email. Authentication replaces this dependency in Milestone 3.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User

pytestmark = pytest.mark.anyio


async def test_bootstrap_account_resolves_current_user(
    api_client: AsyncClient, user: User
) -> None:
    response = await api_client.get("/api/projects")

    assert response.status_code == 200
    assert response.json() == []


async def test_missing_bootstrap_account_returns_401(
    api_client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await api_client.get("/api/projects")

    assert response.status_code == 401
    assert "bootstrap account" in response.json()["detail"]

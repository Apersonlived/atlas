"""Shared pytest fixtures.

The test suite uses an isolated `atlas_test` database. Environment variables
are set before importing the app so the application and Alembic never touch the
development database.
"""

import asyncio
import os
import sys
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://atlas:change-me@localhost:5432/atlas_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("ENVIRONMENT", "test")
os.environ["BOOTSTRAP_EMAIL"] = "owner@test.local"
os.environ.setdefault("SESSION_SECRET", "test-session-secret-value")

from app.api.deps import get_current_user  # noqa: E402
from app.core.config import Settings  # noqa: E402
from app.core.loop import install_selector_policy  # noqa: E402
from app.db.session import get_engine, get_sessionmaker  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import User  # noqa: E402
from app.services.rate_limit import reset_rate_limits  # noqa: E402

install_selector_policy()

_schema_ready = False


def _upgrade_test_database() -> None:
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    command.upgrade(config, "head")


async def _ensure_schema() -> None:
    global _schema_ready
    if not _schema_ready:
        await asyncio.to_thread(_upgrade_test_database)
        _schema_ready = True


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def _reset_rate_limits() -> Iterator[None]:
    """Each test starts with empty in-memory rate-limit buckets."""

    reset_rate_limits()
    yield
    reset_rate_limits()


TEST_CALENDAR_SECRET = "test-calendar-feed-secret-value"
TEST_DISPATCH_SECRET = "test-notification-dispatch-secret"


def _test_settings() -> Settings:
    return Settings(
        environment="test",
        database_url=TEST_DATABASE_URL,
        frontend_origin="http://localhost:5173",
        session_secret="test-session-secret-value",
        calendar_feed_secret=TEST_CALENDAR_SECRET,
        notification_dispatch_secret=TEST_DISPATCH_SECRET,
        public_base_url="https://atlas.test",
        notification_scheduler_enabled=False,
        ntfy_server="https://ntfy.test",
        ntfy_topic=None,
        telegram_bot_token=None,
        telegram_chat_id=None,
        notification_send_timeout_seconds=1,
    )


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Synchronous client for tests that stub the database dependency."""

    with TestClient(create_app(_test_settings())) as test_client:
        yield test_client


@pytest.fixture
def app() -> FastAPI:
    """Application instance bound to the test database."""

    return create_app(_test_settings())


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Provide a clean test database for one test."""

    await _ensure_schema()
    async with get_sessionmaker()() as session:
        await session.execute(
            text(
                "TRUNCATE TABLE notification_logs, notification_settings, "
                "calendar_events, calendar_feeds, focus_interruptions, "
                "focus_sessions, reflections, daily_plan_items, daily_plans, "
                "daily_outcomes, commitment_settings, sessions, "
                "ideas, tasks, projects, users RESTART IDENTITY CASCADE"
            )
        )
        await session.commit()
        yield session

    # Async connections are bound to the current event loop, which anyio
    # recreates for every test, so the pool must not carry connections over.
    await get_engine().dispose()


@pytest.fixture
async def user(db_session: AsyncSession) -> User:
    account = User(email="owner@test.local")
    db_session.add(account)
    await db_session.commit()
    await db_session.refresh(account)
    return account


@pytest.fixture
async def other_user(db_session: AsyncSession) -> User:
    account = User(email="other@test.local")
    db_session.add(account)
    await db_session.commit()
    await db_session.refresh(account)
    return account


@pytest.fixture
def set_user(app: FastAPI) -> Iterator[Callable[[User], None]]:
    """Select which account the next requests act as."""

    def _set(account: User) -> None:
        app.dependency_overrides[get_current_user] = lambda: account

    yield _set
    app.dependency_overrides.clear()


@pytest.fixture
async def api_client(
    app: FastAPI, db_session: AsyncSession
) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


@pytest.fixture
def user_client(
    user: User,
    set_user: Callable[[User], None],
    api_client: AsyncClient,
) -> AsyncClient:
    set_user(user)
    return api_client

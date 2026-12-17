"""Authentication, session, isolation, and rate-limit tests."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models import Project, Session as SessionRow, User
from app.services.auth import set_password

pytestmark = pytest.mark.anyio

PASSWORD = "correct horse battery"
NEW_PASSWORD = "another long passphrase"


async def _register(
    client: AsyncClient,
    email: str = "new@example.com",
    password: str = PASSWORD,
    invite_code: str | None = None,
):
    payload: dict[str, object] = {"email": email, "password": password}
    if invite_code is not None:
        payload["invite_code"] = invite_code
    return await client.post("/api/auth/register", json=payload)


async def test_register_creates_account_and_signs_in(
    api_client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await _register(api_client, email="  New@example.com ")

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert "password" not in body
    assert "password_hash" not in body

    set_cookie = response.headers["set-cookie"]
    assert "atlas_session=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie
    assert "Secure" not in set_cookie

    me = await api_client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "new@example.com"

    projects = await api_client.get("/api/projects")
    assert projects.status_code == 200
    assert projects.json() == []

    user = await db_session.scalar(select(User).where(User.email == "new@example.com"))
    assert user is not None
    assert user.password_hash is not None
    assert user.password_hash.startswith("$argon2id$")
    assert user.password_hash != PASSWORD


async def test_register_rejects_duplicate_email_case_insensitively(
    api_client: AsyncClient,
) -> None:
    first = await _register(api_client, email="owner@example.com")
    assert first.status_code == 201

    duplicate = await _register(api_client, email="OWNER@example.com")

    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "An account with that email already exists."


async def test_register_validates_email_and_password(api_client: AsyncClient) -> None:
    short = await _register(api_client, password="too short")
    assert short.status_code == 422

    bad_email = await _register(api_client, email="not-an-email")
    assert bad_email.status_code == 422

    blank = await _register(api_client, password="            ")
    assert blank.status_code == 422


async def test_login_and_logout_lifecycle(api_client: AsyncClient) -> None:
    await _register(api_client, email="owner@example.com")

    logout = await api_client.post("/api/auth/logout")
    assert logout.status_code == 204
    assert (await api_client.get("/api/auth/me")).status_code == 401

    wrong = await api_client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": "wrong password value"},
    )
    assert wrong.status_code == 401
    assert wrong.json()["detail"] == "Email or password is incorrect."
    assert (await api_client.get("/api/auth/me")).status_code == 401

    login = await api_client.post(
        "/api/auth/login",
        json={"email": "OWNER@example.com", "password": PASSWORD},
    )
    assert login.status_code == 200
    assert login.json()["email"] == "owner@example.com"
    assert (await api_client.get("/api/auth/me")).status_code == 200


async def test_unknown_email_returns_the_same_login_error(
    api_client: AsyncClient,
) -> None:
    response = await api_client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": PASSWORD},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Email or password is incorrect."


async def test_protected_routes_require_a_session(api_client: AsyncClient) -> None:
    for path in (
        "/api/auth/me",
        "/api/projects",
        "/api/projects/guard",
        "/api/tasks",
        "/api/ideas",
        "/api/export/json",
        "/api/export/csv/projects",
        "/api/plans/2026-12-15",
        "/api/momentum",
        "/api/overview",
        "/api/settings/commitment",
        "/api/settings/notifications",
        "/api/notifications/log",
        "/api/calendar/upcoming",
        "/api/calendar/export.ics",
        "/api/calendar/feed",
    ):
        response = await api_client.get(path)
        assert response.status_code == 401, path
        assert response.json()["detail"] == "Please sign in to continue."


async def test_expired_session_is_rejected_and_removed(
    api_client: AsyncClient, db_session: AsyncSession
) -> None:
    await _register(api_client, email="owner@example.com")

    row = await db_session.scalar(select(SessionRow))
    assert row is not None
    row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    await db_session.commit()

    response = await api_client.get("/api/auth/me")

    assert response.status_code == 401
    remaining = await db_session.scalar(select(func.count(SessionRow.id)))
    assert remaining == 0


async def test_password_reset_revokes_existing_sessions(
    api_client: AsyncClient, db_session: AsyncSession
) -> None:
    await _register(api_client, email="owner@example.com")

    updated = await set_password(db_session, "owner@example.com", NEW_PASSWORD)
    assert updated is True

    assert (await api_client.get("/api/auth/me")).status_code == 401

    old_password = await api_client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": PASSWORD},
    )
    assert old_password.status_code == 401

    new_password = await api_client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": NEW_PASSWORD},
    )
    assert new_password.status_code == 200


async def test_set_password_returns_false_for_unknown_account(
    db_session: AsyncSession,
) -> None:
    assert await set_password(db_session, "missing@example.com", NEW_PASSWORD) is False


async def test_invite_code_is_enforced_when_configured(
    api_client: AsyncClient, app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(app.state.settings, "registration_invite_code", "open-sesame")

    missing = await _register(api_client, email="one@example.com")
    assert missing.status_code == 403

    wrong = await _register(
        api_client, email="two@example.com", invite_code="wrong-code"
    )
    assert wrong.status_code == 403

    accepted = await _register(
        api_client, email="three@example.com", invite_code="open-sesame"
    )
    assert accepted.status_code == 201


async def test_login_is_rate_limited_per_ip_and_email(
    api_client: AsyncClient,
) -> None:
    await _register(api_client, email="owner@example.com")
    await api_client.post("/api/auth/logout")

    for _ in range(10):
        attempt = await api_client.post(
            "/api/auth/login",
            json={"email": "owner@example.com", "password": "wrong password value"},
        )
        assert attempt.status_code == 401

    limited = await api_client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": PASSWORD},
    )
    assert limited.status_code == 429
    assert "Too many attempts" in limited.json()["detail"]
    assert int(limited.headers["retry-after"]) >= 1


async def test_registration_is_rate_limited_per_ip(api_client: AsyncClient) -> None:
    for index in range(5):
        created = await _register(api_client, email=f"user{index}@example.com")
        assert created.status_code == 201

    limited = await _register(api_client, email="user5@example.com")
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers


async def test_two_accounts_are_isolated_with_real_sessions(
    app: FastAPI, db_session: AsyncSession
) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as first:
        register_first = await _register(first, email="first@example.com")
        assert register_first.status_code == 201
        project = await first.post(
            "/api/projects", json={"title": "Private project"}
        )
        assert project.status_code == 201
        project_id = project.json()["id"]

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as second:
            register_second = await _register(second, email="second@example.com")
            assert register_second.status_code == 201

            assert (await second.get("/api/projects")).json() == []
            assert (await second.get(f"/api/projects/{project_id}")).status_code == 404
            assert (
                await second.patch(
                    f"/api/projects/{project_id}", json={"title": "Hijacked"}
                )
            ).status_code == 404
            assert (await second.delete(f"/api/projects/{project_id}")).status_code == 404

        still_there = await first.get("/api/projects")
        assert [item["title"] for item in still_there.json()] == ["Private project"]

    stored = await db_session.scalar(select(func.count(Project.id)))
    assert stored == 1


async def test_fresh_account_loads_settings_and_guard_concurrently(
    app: FastAPI, db_session: AsyncSession
) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        registered = await _register(client, email="fresh@example.com")
        assert registered.status_code == 201

        responses = await asyncio.gather(
            client.get("/api/settings/commitment"),
            client.get("/api/projects/guard"),
            client.get("/api/momentum"),
            client.get("/api/overview"),
        )

    assert [response.status_code for response in responses] == [200, 200, 200, 200]


def test_cookie_secure_flag_follows_environment() -> None:
    development = Settings(
        environment="development",
        database_url="postgresql+psycopg://atlas:postgres@localhost:5432/atlas",
        session_secret="x" * 32,
    )
    production = Settings(
        environment="production",
        database_url="postgresql+psycopg://atlas:postgres@localhost:5432/atlas",
        session_secret="x" * 32,
    )
    explicit = Settings(
        environment="production",
        database_url="postgresql+psycopg://atlas:postgres@localhost:5432/atlas",
        session_secret="x" * 32,
        session_cookie_secure=False,
    )

    assert development.cookie_secure is False
    assert production.cookie_secure is True
    assert explicit.cookie_secure is False

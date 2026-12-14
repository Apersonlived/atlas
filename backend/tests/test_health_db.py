"""Database readiness tests with a stubbed session."""

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import get_session


class _OkSession:
    async def execute(self, statement: object) -> None:
        return None


class _FailingSession:
    async def execute(self, statement: object) -> None:
        raise SQLAlchemyError("database is down")


def test_health_db_returns_ok(client: TestClient) -> None:
    client.app.dependency_overrides[get_session] = lambda: _OkSession()

    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_db_returns_503_on_failure(client: TestClient) -> None:
    client.app.dependency_overrides[get_session] = lambda: _FailingSession()

    response = client.get("/health/db")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is unavailable."

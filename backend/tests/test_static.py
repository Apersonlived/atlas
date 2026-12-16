"""Single-origin static serving tests."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _settings(static_dir: Path | None) -> Settings:
    return Settings(
        environment="test",
        database_url=(
            "postgresql+psycopg://atlas:change-me@localhost:5432/atlas_test"
        ),
        session_secret="test-session-secret-value",
        static_dir=static_dir,
    )


def _build_dist(directory: Path) -> Path:
    (directory / "index.html").write_text(
        '<!doctype html><div id="root"></div>', encoding="utf-8"
    )
    assets = directory / "assets"
    assets.mkdir()
    (assets / "app.js").write_text("console.log('atlas')", encoding="utf-8")
    (directory / "robots.txt").write_text("User-agent: *\n", encoding="utf-8")
    return directory


def test_serves_spa_assets_and_history_fallback(tmp_path: Path) -> None:
    dist = _build_dist(tmp_path)

    with TestClient(create_app(_settings(dist))) as client:
        index = client.get("/")
        assert index.status_code == 200
        assert '<div id="root"></div>' in index.text

        deep_link = client.get("/projects/3")
        assert deep_link.status_code == 200
        assert deep_link.text == index.text

        asset = client.get("/assets/app.js")
        assert asset.status_code == 200
        assert "javascript" in asset.headers["content-type"]

        assert client.get("/robots.txt").text.startswith("User-agent: *")
        assert client.get("/health").status_code == 200

        unknown_api = client.get("/api/does-not-exist")
        assert unknown_api.status_code == 404
        assert unknown_api.headers["content-type"].startswith(
            "application/json"
        )
        assert unknown_api.json()["detail"] == "Not found."


def test_does_not_serve_frontend_without_static_dir() -> None:
    with TestClient(create_app(_settings(None))) as client:
        assert client.get("/projects/3").status_code == 404


def test_skips_frontend_when_static_dir_has_no_index(tmp_path: Path) -> None:
    with TestClient(create_app(_settings(tmp_path))) as client:
        assert client.get("/").status_code == 404

"""Pydantic schemas for health responses."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Liveness payload for `GET /health`."""

    status: Literal["ok"] = "ok"
    app: str
    version: str


class DatabaseHealthResponse(BaseModel):
    """Readiness payload for `GET /health/db`."""

    status: Literal["ok"] = "ok"
    database: Literal["ok"] = "ok"

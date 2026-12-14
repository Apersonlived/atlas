"""Pydantic schemas for API responses."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Liveness payload for `GET /health`."""

    status: Literal["ok"] = "ok"
    app: str
    version: str

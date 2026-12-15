"""Commitment settings schemas."""

from pydantic import BaseModel, ConfigDict, Field


class CommitmentSettingsRead(BaseModel):
    """Planning limits and the opt-in momentum preference."""

    model_config = ConfigDict(from_attributes=True)

    active_project_limit: int
    daily_capacity_minutes: int
    momentum_enabled: bool


class CommitmentSettingsUpdate(BaseModel):
    """Partial update for commitment settings."""

    active_project_limit: int | None = Field(default=None, gt=0, le=50)
    daily_capacity_minutes: int | None = Field(default=None, gt=0, le=1440)
    momentum_enabled: bool | None = None

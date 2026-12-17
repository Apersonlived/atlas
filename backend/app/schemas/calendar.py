"""Calendar export and subscription schemas."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class CalendarFeedRead(BaseModel):
    """Status of the account's tokenized calendar feed."""

    active: bool
    url: str | None
    token_created_at: datetime | None


class CalendarUpcomingEvent(BaseModel):
    """One read-only all-day entry for the Calendar page preview."""

    kind: Literal["due", "plan"]
    title: str
    lines: list[str]


class CalendarUpcomingDay(BaseModel):
    """All-day entries grouped by calendar date."""

    date: date
    events: list[CalendarUpcomingEvent]


class CalendarUpcomingRead(BaseModel):
    """The next seven days of due and planned work."""

    from_date: date
    to_date: date
    days: list[CalendarUpcomingDay]

"""Canonical Pydantic security event model and projection to analytics DataFrames."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import ipaddress
from typing import Any, Sequence

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from kpis import SLA_DAYS
from normalization.severity_mapper import (
    CanonicalSeverity,
    normalize_severity,
)

DEFAULT_NON_SLA_DAYS = 180


def _parse_utc_datetime(value: Any) -> datetime:
    """Parse a datetime, date, ISO-8601 string, or Unix epoch into UTC-aware datetime."""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        ts = float(value)
        if abs(ts) > 1e11:  # epoch milliseconds
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("Timestamp string cannot be empty")
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(text)
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            pass
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y/%m/%d %H:%M:%S",
            "%m/%d/%Y %H:%M:%S",
            "%Y-%m-%d",
        ):
            try:
                return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
    raise ValueError(f"Unparseable timestamp value: {value!r}")


def _validate_optional_ip(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return str(ipaddress.ip_address(text))


class CanonicalSecurityEvent(BaseModel):
    """Unified, vendor-agnostic security event/finding record."""

    model_config = ConfigDict(str_strip_whitespace=True)

    event_id: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    event_type: str = Field(..., min_length=1)
    severity: CanonicalSeverity
    source_ip: str | None = None
    destination_ip: str | None = None
    timestamp: datetime
    asset: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    risk_score: float = Field(..., ge=0.0, le=100.0)

    # Optional GRC / finding lifecycle fields
    status: str | None = None
    opened: datetime | None = None
    due: datetime | None = None
    closed: datetime | None = None
    owner: str | None = None

    # Optional deduplication metadata
    fingerprint: str | None = None
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    occurrence_count: int = Field(default=1, ge=1)

    @field_validator("severity", mode="before")
    @classmethod
    def _coerce_severity(cls, value: Any) -> CanonicalSeverity:
        return normalize_severity(value, scale="auto")

    @field_validator("source_ip", "destination_ip", mode="before")
    @classmethod
    def _coerce_ip(cls, value: Any) -> str | None:
        return _validate_optional_ip(value)

    @field_validator("timestamp", mode="before")
    @classmethod
    def _coerce_timestamp(cls, value: Any) -> datetime:
        return _parse_utc_datetime(value)

    @field_validator("opened", "due", "closed", "first_seen", "last_seen", mode="before")
    @classmethod
    def _coerce_optional_datetime(cls, value: Any) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return _parse_utc_datetime(value)

    @field_serializer("timestamp", "opened", "due", "closed", "first_seen", "last_seen")
    def _serialize_dt(self, dt: datetime | None) -> str | None:
        if dt is None:
            return None
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def events_to_findings_df(events: Sequence[CanonicalSecurityEvent]) -> pd.DataFrame:
    """Project canonical events into the findings DataFrame expected by analytics.py."""
    columns = ["id", "source", "severity", "opened", "due", "closed", "owner"]
    if not events:
        return pd.DataFrame(columns=columns)

    rows = []
    for ev in events:
        opened_dt = (ev.opened or ev.timestamp).astimezone(timezone.utc).replace(tzinfo=None)
        if ev.due is not None:
            due_dt = ev.due.astimezone(timezone.utc).replace(tzinfo=None)
        else:
            sla_days = SLA_DAYS.get(ev.severity, DEFAULT_NON_SLA_DAYS)
            due_dt = opened_dt + timedelta(days=sla_days)
        closed_dt = (
            ev.closed.astimezone(timezone.utc).replace(tzinfo=None)
            if ev.closed is not None
            else pd.NaT
        )
        rows.append(
            {
                "id": ev.event_id,
                "source": ev.source,
                "severity": ev.severity,
                "opened": pd.Timestamp(opened_dt),
                "due": pd.Timestamp(due_dt),
                "closed": pd.Timestamp(closed_dt) if pd.notna(closed_dt) else pd.NaT,
                "owner": ev.owner or "Unassigned",
            }
        )
    return pd.DataFrame(rows, columns=columns)

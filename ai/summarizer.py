"""AI-assisted (with deterministic fallback) security incident summarization."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timezone
from typing import Any, Literal, Sequence

from pydantic import BaseModel, Field

from ai.provider import LLMProvider, get_default_provider, sanitize_untrusted_text
from normalization.canonical_schema import CanonicalSecurityEvent
from normalization.severity_mapper import SEVERITY_RANK


class _LLMIncidentNarrative(BaseModel):
    headline: str = Field(..., min_length=1)
    potential_business_impact: str = Field(..., min_length=1)
    cited_event_ids: list[str] = Field(default_factory=list)


class IncidentSummary(BaseModel):
    """Structured incident summary with deterministically verified counts and IDs."""

    mode: Literal["ai", "deterministic"]
    headline: str
    affected_assets: list[str]
    severity_breakdown: dict[str, int]
    time_window: str
    potential_business_impact: str
    cited_event_ids: list[str]
    incident_groups: list[dict[str, Any]] = Field(default_factory=list)


def _group_events(events: Sequence[CanonicalSecurityEvent]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[CanonicalSecurityEvent]] = defaultdict(list)
    for ev in events:
        day = ev.timestamp.astimezone(timezone.utc).date().isoformat()
        grouped[(ev.asset, ev.severity, day)].append(ev)

    groups = []
    for (asset, severity, day), items in grouped.items():
        groups.append(
            {
                "asset": asset,
                "severity": severity,
                "day": day,
                "count": len(items),
                "event_ids": [e.event_id for e in items],
                "event_types": sorted({e.event_type for e in items}),
            }
        )
    groups.sort(
        key=lambda g: (-SEVERITY_RANK.get(g["severity"], 0), -g["count"], g["day"], g["asset"])
    )
    return groups


def _deterministic_summary(
    events: Sequence[CanonicalSecurityEvent],
    affected_assets: list[str],
    severity_breakdown: dict[str, int],
    time_window: str,
    groups: list[dict[str, Any]],
) -> IncidentSummary:
    if not events:
        return IncidentSummary(
            mode="deterministic",
            headline="No security events to summarize.",
            affected_assets=[],
            severity_breakdown={},
            time_window="N/A",
            potential_business_impact="No active incident impact observed in the provided window.",
            cited_event_ids=[],
            incident_groups=[],
        )

    crit = severity_breakdown.get("Critical", 0)
    high = severity_breakdown.get("High", 0)
    top_events = sorted(
        events, key=lambda e: (-SEVERITY_RANK.get(e.severity, 0), -e.risk_score, e.event_id)
    )
    cited = [e.event_id for e in top_events[:5]]

    headline = (
        f"{len(events)} normalized security event(s) across {len(affected_assets)} asset(s) "
        f"({crit} Critical, {high} High) during {time_window}."
    )
    if crit > 0:
        impact = (
            f"High potential business impact: {crit} Critical event(s) affecting "
            f"{', '.join(affected_assets[:3])} require immediate triage and containment."
        )
    elif high > 0:
        impact = (
            f"Elevated operational risk: {high} High-severity event(s) observed on "
            f"{', '.join(affected_assets[:3])}; prioritize within 30-day SLA."
        )
    else:
        impact = "Moderate/low operational impact; monitor and address within standard remediation SLAs."

    return IncidentSummary(
        mode="deterministic",
        headline=headline,
        affected_assets=affected_assets,
        severity_breakdown=severity_breakdown,
        time_window=time_window,
        potential_business_impact=impact,
        cited_event_ids=cited,
        incident_groups=groups,
    )


def summarize_incidents(
    events: Sequence[CanonicalSecurityEvent],
    provider: LLMProvider | None = None,
) -> IncidentSummary:
    """Group canonical events and generate an AI or deterministic incident summary.

    Severity counts, affected assets, time window, and cited IDs are always
    verified deterministically against the input events.
    """
    active_provider = provider if provider is not None else get_default_provider()

    if not events:
        return _deterministic_summary([], [], {}, "N/A", [])

    sev_counts = Counter(e.severity for e in events)
    severity_breakdown = {
        sev: sev_counts[sev]
        for sev in ("Critical", "High", "Medium", "Low", "Info")
        if sev_counts.get(sev, 0) > 0
    }
    affected_assets = sorted({e.asset for e in events})
    timestamps = sorted(e.timestamp.astimezone(timezone.utc) for e in events)
    start_day = timestamps[0].date().isoformat()
    end_day = timestamps[-1].date().isoformat()
    time_window = start_day if start_day == end_day else f"{start_day} to {end_day}"
    groups = _group_events(events)

    fallback = _deterministic_summary(events, affected_assets, severity_breakdown, time_window, groups)
    if not active_provider.is_enabled:
        return fallback

    valid_ids = {e.event_id for e in events}
    sanitized_events = [
        {
            "event_id": e.event_id,
            "source": sanitize_untrusted_text(e.source, 60),
            "event_type": sanitize_untrusted_text(e.event_type, 80),
            "severity": e.severity,
            "asset": sanitize_untrusted_text(e.asset, 80),
            "timestamp": e.timestamp.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "risk_score": e.risk_score,
            "description": sanitize_untrusted_text(e.description, 220),
        }
        for e in events[:50]
    ]

    payload = {
        "severity_breakdown": severity_breakdown,
        "affected_assets": affected_assets,
        "time_window": time_window,
        "incident_groups": groups[:15],
        "events": sanitized_events,
    }
    system_prompt = (
        "You are a senior cybersecurity incident analyst. Summarize the grouped security events "
        "into a concise executive headline, potential business impact, and cited_event_ids using "
        "ONLY real event_id values present in the input payload."
    )

    llm_out = active_provider.generate_structured(
        system_prompt=system_prompt,
        user_payload=payload,
        response_model=_LLMIncidentNarrative,
    )
    if llm_out is None:
        return fallback

    # Strictly ground cited IDs to real event IDs from input
    grounded_ids = [eid for eid in llm_out.cited_event_ids if eid in valid_ids]
    if not grounded_ids:
        grounded_ids = fallback.cited_event_ids

    return IncidentSummary(
        mode="ai",
        headline=llm_out.headline.strip(),
        affected_assets=affected_assets,
        severity_breakdown=severity_breakdown,
        time_window=time_window,
        potential_business_impact=llm_out.potential_business_impact.strip(),
        cited_event_ids=grounded_ids,
        incident_groups=groups,
    )

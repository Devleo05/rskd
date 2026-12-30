"""Deterministic SHA-256 fingerprinting and upsert/merge deduplication."""
from __future__ import annotations

from datetime import timezone
import hashlib
import re
from typing import Iterable

from normalization.canonical_schema import CanonicalSecurityEvent
from normalization.severity_mapper import SEVERITY_RANK

_WS_RE = re.compile(r"\s+")


def _norm_token(value: str) -> str:
    return _WS_RE.sub(" ", value.strip().lower())


def compute_fingerprint(event: CanonicalSecurityEvent) -> str:
    """Compute a deterministic SHA-256 fingerprint for a CanonicalSecurityEvent.

    Uses ``(source, asset, event_type, description, opened_day)`` in UTC.
    """
    opened_ref = (event.opened or event.timestamp).astimezone(timezone.utc)
    opened_day = opened_ref.date().isoformat()
    key = "|".join(
        [
            _norm_token(event.source),
            _norm_token(event.asset),
            _norm_token(event.event_type),
            _norm_token(event.description),
            opened_day,
        ]
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def _merge_events(
    base: CanonicalSecurityEvent,
    incoming: CanonicalSecurityEvent,
    fp: str,
) -> CanonicalSecurityEvent:
    """Merge an incoming duplicate event into the existing record."""
    base_first = base.first_seen or base.timestamp
    base_last = base.last_seen or base.timestamp
    inc_first = incoming.first_seen or incoming.timestamp
    inc_last = incoming.last_seen or incoming.timestamp

    first_seen = min(base_first, inc_first)
    last_seen = max(base_last, inc_last)

    # Keep the higher severity and higher risk score
    severity = (
        incoming.severity
        if SEVERITY_RANK[incoming.severity] > SEVERITY_RANK[base.severity]
        else base.severity
    )
    risk_score = max(base.risk_score, incoming.risk_score)

    # Prefer lifecycle updates from the newer observation
    incoming_is_newer = inc_last >= base_last
    status = incoming.status if (incoming_is_newer and incoming.status) else (base.status or incoming.status)
    closed = incoming.closed if (incoming_is_newer and incoming.closed) else (base.closed or incoming.closed)
    owner = incoming.owner if (incoming_is_newer and incoming.owner) else (base.owner or incoming.owner)
    due = base.due or incoming.due
    opened = min(d for d in (base.opened, incoming.opened) if d is not None) if (base.opened or incoming.opened) else None

    return base.model_copy(
        update={
            "severity": severity,
            "risk_score": risk_score,
            "status": status,
            "opened": opened,
            "due": due,
            "closed": closed,
            "owner": owner,
            "source_ip": base.source_ip or incoming.source_ip,
            "destination_ip": base.destination_ip or incoming.destination_ip,
            "fingerprint": fp,
            "first_seen": first_seen,
            "last_seen": last_seen,
            "occurrence_count": base.occurrence_count + incoming.occurrence_count,
        }
    )


def deduplicate_events(
    events: Iterable[CanonicalSecurityEvent],
    existing: Iterable[CanonicalSecurityEvent] | None = None,
) -> list[CanonicalSecurityEvent]:
    """Deduplicate events via SHA-256 fingerprint with upsert/merge semantics.

    Preserves first-seen and last-seen timestamps and increments occurrence_count.
    """
    store: dict[str, CanonicalSecurityEvent] = {}

    if existing is not None:
        for ev in existing:
            fp = ev.fingerprint or compute_fingerprint(ev)
            initialized = ev.model_copy(
                update={
                    "fingerprint": fp,
                    "first_seen": ev.first_seen or ev.timestamp,
                    "last_seen": ev.last_seen or ev.timestamp,
                }
            )
            if fp in store:
                store[fp] = _merge_events(store[fp], initialized, fp)
            else:
                store[fp] = initialized

    for ev in events:
        fp = compute_fingerprint(ev)
        initialized = ev.model_copy(
            update={
                "fingerprint": fp,
                "first_seen": ev.first_seen or ev.timestamp,
                "last_seen": ev.last_seen or ev.timestamp,
            }
        )
        if fp in store:
            store[fp] = _merge_events(store[fp], initialized, fp)
        else:
            store[fp] = initialized

    return list(store.values())

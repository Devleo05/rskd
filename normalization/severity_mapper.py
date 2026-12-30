"""Deterministic severity normalization across security tool and SIEM scales."""
from __future__ import annotations

import re
from typing import Any, Literal

CanonicalSeverity = Literal["Critical", "High", "Medium", "Low", "Info"]
CANONICAL_SEVERITIES: tuple[CanonicalSeverity, ...] = (
    "Critical",
    "High",
    "Medium",
    "Low",
    "Info",
)

SEVERITY_RANK: dict[CanonicalSeverity, int] = {
    "Info": 0,
    "Low": 1,
    "Medium": 2,
    "High": 3,
    "Critical": 4,
}

DEFAULT_RISK_SCORE_BY_SEVERITY: dict[CanonicalSeverity, float] = {
    "Critical": 90.0,
    "High": 70.0,
    "Medium": 50.0,
    "Low": 25.0,
    "Info": 10.0,
}

_LABEL_MAP: dict[str, CanonicalSeverity] = {
    "critical": "Critical",
    "crit": "Critical",
    "very high": "Critical",
    "severe": "Critical",
    "high": "High",
    "medium": "Medium",
    "med": "Medium",
    "moderate": "Medium",
    "low": "Low",
    "minor": "Low",
    "informational": "Info",
    "information": "Info",
    "info": "Info",
    "none": "Info",
}

_PRIORITY_MAP: dict[str, CanonicalSeverity] = {
    "p0": "Critical",
    "p1": "High",
    "p2": "Medium",
    "p3": "Low",
    "p4": "Info",
    "sev0": "Critical",
    "sev1": "Critical",
    "sev2": "High",
    "sev3": "Medium",
    "sev4": "Low",
    "sev5": "Info",
}

_NUMERIC_RE = re.compile(r"^-?\d+(\.\d+)?$")


def map_cvss_severity(score: float) -> CanonicalSeverity:
    """Map CVSS v3/v4 numeric score (0.0–10.0) to canonical severity."""
    val = float(score)
    if val < 0.0 or val > 10.0:
        raise ValueError(f"CVSS score must be between 0.0 and 10.0, got {score!r}")
    if val >= 9.0:
        return "Critical"
    if val >= 7.0:
        return "High"
    if val >= 4.0:
        return "Medium"
    if val > 0.0:
        return "Low"
    return "Info"


def map_splunk_risk_score(score: float) -> CanonicalSeverity:
    """Map Splunk Enterprise Security risk_score (0–100) to canonical severity."""
    val = float(score)
    if val < 0.0 or val > 100.0:
        raise ValueError(f"Splunk risk_score must be between 0 and 100, got {score!r}")
    if val >= 80.0:
        return "Critical"
    if val >= 60.0:
        return "High"
    if val >= 40.0:
        return "Medium"
    if val >= 20.0:
        return "Low"
    return "Info"


def map_qradar_magnitude(magnitude: float) -> CanonicalSeverity:
    """Map IBM QRadar offense magnitude (0–10) to canonical severity."""
    val = float(magnitude)
    if val < 0.0 or val > 10.0:
        raise ValueError(f"QRadar magnitude must be between 0 and 10, got {magnitude!r}")
    if val >= 9.0:
        return "Critical"
    if val >= 7.0:
        return "High"
    if val >= 4.0:
        return "Medium"
    if val >= 2.0:
        return "Low"
    return "Info"


def map_sentinel_severity(label: str) -> CanonicalSeverity:
    """Map Microsoft Sentinel severity labels (High/Medium/Low/Informational/Critical)."""
    key = str(label).strip().lower()
    if key in _LABEL_MAP:
        return _LABEL_MAP[key]
    raise ValueError(f"Unrecognized Sentinel severity label: {label!r}")


def map_priority_code(code: str) -> CanonicalSeverity:
    """Map priority/severity codes (P0–P4, SEV0–SEV5) to canonical severity."""
    key = str(code).strip().lower().replace("-", "").replace("_", "").replace(" ", "")
    if key in _PRIORITY_MAP:
        return _PRIORITY_MAP[key]
    raise ValueError(f"Unrecognized priority code: {code!r}")


def severity_to_default_risk_score(severity: CanonicalSeverity) -> float:
    """Return a deterministic 0–100 risk score for a canonical severity."""
    return DEFAULT_RISK_SCORE_BY_SEVERITY[severity]


def normalize_severity(value: Any, scale: str = "auto") -> CanonicalSeverity:
    """Deterministically normalize a vendor severity value into canonical form.

    Supported scales: ``auto``, ``cvss``, ``splunk``, ``qradar``,
    ``sentinel``, ``priority``, ``label``.
    """
    if value is None or isinstance(value, bool):
        raise ValueError(f"Invalid severity value: {value!r}")

    scale_key = scale.strip().lower()

    if scale_key == "cvss":
        return map_cvss_severity(float(value))
    if scale_key == "splunk":
        return map_splunk_risk_score(float(value))
    if scale_key == "qradar":
        return map_qradar_magnitude(float(value))
    if scale_key == "sentinel":
        return map_sentinel_severity(str(value))
    if scale_key == "priority":
        return map_priority_code(str(value))
    if scale_key == "label":
        return map_sentinel_severity(str(value))

    if scale_key != "auto":
        raise ValueError(f"Unknown severity scale: {scale!r}")

    if isinstance(value, (int, float)):
        num = float(value)
        if 0.0 <= num <= 10.0:
            return map_cvss_severity(num)
        if 10.0 < num <= 100.0:
            return map_splunk_risk_score(num)
        raise ValueError(f"Numeric severity out of supported ranges (0-10 or 0-100): {value!r}")

    text = str(value).strip()
    if not text:
        raise ValueError("Severity value cannot be empty")

    lowered = text.lower()
    if lowered in _LABEL_MAP:
        return _LABEL_MAP[lowered]

    compact = lowered.replace("-", "").replace("_", "").replace(" ", "")
    if compact in _PRIORITY_MAP:
        return _PRIORITY_MAP[compact]

    if _NUMERIC_RE.match(text):
        return normalize_severity(float(text), scale="auto")

    raise ValueError(f"Unrecognized severity value: {value!r}")

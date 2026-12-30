"""Declarative dict/YAML field mapping, UTC timestamp, and asset normalization."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timezone
import json
from pathlib import Path
import re
from typing import Any, Iterable, Mapping

from normalization.canonical_schema import _parse_utc_datetime
from normalization.severity_mapper import (
    normalize_severity,
    severity_to_default_risk_score,
)

try:
    import yaml  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover
    yaml = None

_WS_RE = re.compile(r"\s+")
_DATETIME_FIELDS = ("timestamp", "opened", "due", "closed")


@dataclass
class FieldMappingConfig:
    """Declarative mapping specification from a vendor schema to canonical fields."""

    source_name: str
    field_map: dict[str, str | list[str]]
    severity_scale: str = "auto"
    defaults: dict[str, Any] = field(default_factory=dict)
    asset_aliases: dict[str, str] = field(default_factory=dict)


def normalize_timestamp(value: Any) -> str:
    """Normalize any supported timestamp representation into UTC ISO-8601 (Z)."""
    dt = _parse_utc_datetime(value)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_asset_name(
    asset: Any,
    aliases: Mapping[str, str] | None = None,
) -> str:
    """Normalize asset identifiers (trim, collapse whitespace, resolve aliases)."""
    if asset is None:
        return ""
    cleaned = _WS_RE.sub(" ", str(asset).strip()).rstrip(".")
    if not cleaned:
        return ""
    if aliases:
        alias_lookup = {k.strip().lower(): v for k, v in aliases.items()}
        mapped = alias_lookup.get(cleaned.lower())
        if mapped:
            return mapped
    return cleaned


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    """Minimal YAML subset parser for flat/nested key-value configs when PyYAML is absent."""
    root: dict[str, Any] = {}
    current_section: dict[str, Any] | None = None
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if ":" not in line:
            continue
        key, val = line.strip().split(":", 1)
        key = key.strip().strip('"').strip("'")
        val = val.strip()
        if indent == 0:
            if not val:
                section: dict[str, Any] = {}
                root[key] = section
                current_section = section
            else:
                root[key] = _coerce_yaml_scalar(val)
                current_section = None
        elif current_section is not None:
            current_section[key] = _coerce_yaml_scalar(val)
    return root


def _coerce_yaml_scalar(val: str) -> Any:
    if val.startswith("[") and val.endswith("]"):
        items = [item.strip().strip('"').strip("'") for item in val[1:-1].split(",") if item.strip()]
        return items
    stripped = val.strip('"').strip("'")
    if stripped.lower() == "true":
        return True
    if stripped.lower() == "false":
        return False
    return stripped


def load_mapping_config(source: Mapping[str, Any] | Path | str) -> FieldMappingConfig:
    """Load a FieldMappingConfig from a dict, JSON file, or YAML file."""
    if isinstance(source, (Path, str)):
        path = Path(source)
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".json":
            data = json.loads(text)
        elif yaml is not None:
            data = yaml.safe_load(text) or {}
        else:
            data = _parse_simple_yaml(text)
    else:
        data = dict(source)

    return FieldMappingConfig(
        source_name=str(data.get("source_name", "unknown")),
        field_map=dict(data.get("field_map", {})),
        severity_scale=str(data.get("severity_scale", "auto")),
        defaults=dict(data.get("defaults", {})),
        asset_aliases=dict(data.get("asset_aliases", {})),
    )


def _extract_field(raw: Mapping[str, Any], spec: str | list[str]) -> Any:
    candidates = [spec] if isinstance(spec, str) else list(spec)
    for key in candidates:
        if key in raw and raw[key] is not None and raw[key] != "":
            return raw[key]
    return None


def map_record(raw: Mapping[str, Any], config: FieldMappingConfig) -> dict[str, Any]:
    """Map a single raw vendor record into a normalized canonical-ready dict."""
    mapped: dict[str, Any] = dict(config.defaults)
    mapped.setdefault("source", config.source_name)

    for canonical_key, vendor_spec in config.field_map.items():
        val = _extract_field(raw, vendor_spec)
        if val is not None:
            mapped[canonical_key] = val

    # Normalize timestamps to UTC ISO-8601 when present
    for dt_key in _DATETIME_FIELDS:
        if dt_key in mapped and mapped[dt_key] is not None and mapped[dt_key] != "":
            mapped[dt_key] = normalize_timestamp(mapped[dt_key])

    # Normalize asset identifier
    if "asset" in mapped and mapped["asset"] is not None:
        mapped["asset"] = normalize_asset_name(mapped["asset"], aliases=config.asset_aliases)

    # Normalize severity using configured scale (also allow deriving from risk_score if missing)
    if "severity" in mapped and mapped["severity"] is not None and mapped["severity"] != "":
        mapped["severity"] = normalize_severity(mapped["severity"], scale=config.severity_scale)
    elif "risk_score" in mapped and mapped["risk_score"] is not None and mapped["risk_score"] != "":
        mapped["severity"] = normalize_severity(mapped["risk_score"], scale=config.severity_scale)

    # Populate default numeric risk_score from canonical severity if omitted
    if ("risk_score" not in mapped or mapped["risk_score"] is None or mapped["risk_score"] == "") and "severity" in mapped:
        mapped["risk_score"] = severity_to_default_risk_score(mapped["severity"])

    return mapped


def map_records(
    records: Iterable[Mapping[str, Any]],
    config: FieldMappingConfig,
) -> list[dict[str, Any]]:
    """Map an iterable of raw vendor records using ``config``."""
    return [map_record(rec, config) for rec in records]

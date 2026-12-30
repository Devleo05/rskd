"""JSON array and NDJSON security event ingestion adapter."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from ingestion.base_adapter import BaseAdapter
from normalization.field_mapper import FieldMappingConfig, load_mapping_config

DEFAULT_JSON_MAPPING = FieldMappingConfig(
    source_name="JSON Security Events",
    severity_scale="auto",
    field_map={
        "event_id": ["event_id", "id", "alert_id", "uuid"],
        "source": ["source", "vendor", "tool", "product"],
        "event_type": ["event_type", "type", "rule_name", "alert_name", "category"],
        "severity": ["severity", "sev", "level", "priority", "risk_score"],
        "source_ip": ["source_ip", "src_ip", "src", "IPAddress", "sourceip"],
        "destination_ip": ["destination_ip", "dest_ip", "dst_ip", "dst"],
        "timestamp": ["timestamp", "time", "_time", "TimeGenerated", "opened", "created_at"],
        "asset": ["asset", "host", "hostname", "CompromisedEntity", "target"],
        "description": ["description", "message", "msg", "summary", "title"],
        "risk_score": ["risk_score", "score"],
        "status": ["status", "state"],
        "opened": ["opened", "created_at"],
        "due": ["due", "due_date"],
        "closed": ["closed", "closed_at", "resolved_at"],
        "owner": ["owner", "assignee"],
    },
)

_CONTAINER_KEYS = ("events", "records", "results", "items", "alerts", "data")


class JsonAdapter(BaseAdapter):
    """Loads JSON array, wrapped object, or NDJSON security event files."""

    def __init__(
        self,
        path: Path | str,
        *,
        mapping_config: FieldMappingConfig | Mapping[str, Any] | Path | str | None = None,
        source_name: str | None = None,
    ) -> None:
        self.path = Path(path)
        if mapping_config is None:
            self._config = DEFAULT_JSON_MAPPING
        elif isinstance(mapping_config, FieldMappingConfig):
            self._config = mapping_config
        else:
            self._config = load_mapping_config(mapping_config)
        self.source_name = source_name or self._config.source_name

    def get_mapping_config(self) -> FieldMappingConfig:
        return self._config

    def load(self) -> list[dict[str, Any]]:
        text = self.path.read_text(encoding="utf-8").strip()
        if not text:
            return []

        # Try full JSON document first (array, wrapper dict, or single object)
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [dict(item) if isinstance(item, dict) else {"_raw": item} for item in parsed]
            if isinstance(parsed, dict):
                for key in _CONTAINER_KEYS:
                    if isinstance(parsed.get(key), list):
                        return [
                            dict(item) if isinstance(item, dict) else {"_raw": item}
                            for item in parsed[key]
                        ]
                return [parsed]
            return [{"_raw": parsed}]
        except json.JSONDecodeError:
            pass

        # Fallback: NDJSON (one JSON object per line)
        records: list[dict[str, Any]] = []
        for idx, raw_line in enumerate(text.splitlines(), start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                records.append(dict(obj) if isinstance(obj, dict) else {"_raw": obj, "_line": idx})
            except json.JSONDecodeError as exc:
                records.append({"_raw_line": line, "_line": idx, "_parse_error": str(exc)})
        return records

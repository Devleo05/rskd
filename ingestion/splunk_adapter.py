"""Splunk Enterprise Security notable-event adapter (file export & REST Search API)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

import httpx
import pandas as pd

from ingestion.base_adapter import BaseAdapter
from normalization.field_mapper import FieldMappingConfig, load_mapping_config

SPLUNK_MAPPING = FieldMappingConfig(
    source_name="Splunk",
    severity_scale="splunk",
    field_map={
        "event_id": ["event_id", "notable_id", "sid", "_cd"],
        "event_type": ["rule_name", "search_name", "event_type"],
        "severity": ["risk_score", "severity", "urgency"],
        "source_ip": ["src_ip", "src", "source_ip"],
        "destination_ip": ["dest_ip", "dest", "dst_ip", "destination_ip"],
        "timestamp": ["_time", "timestamp", "time"],
        "asset": ["host", "dest", "src", "asset"],
        "description": ["rule_description", "description", "rule_name", "_raw"],
        "risk_score": ["risk_score", "score"],
        "status": ["status_label", "status"],
        "opened": ["opened", "_time"],
        "closed": ["closed", "resolved_at"],
        "owner": ["owner"],
    },
    defaults={"event_type": "Splunk Notable Event"},
)


class SplunkAdapter(BaseAdapter):
    """Ingests Splunk notable events from JSON/NDJSON/CSV exports or Splunk REST API."""

    source_name = "Splunk"

    def __init__(
        self,
        path: Path | str | None = None,
        *,
        base_url: str | None = None,
        token: str | None = None,
        search_query: str | None = None,
        mapping_config: FieldMappingConfig | Mapping[str, Any] | Path | str | None = None,
        source_name: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.path = Path(path) if path is not None else None
        self.base_url = base_url or os.environ.get("SPLUNK_BASE_URL")
        self.token = token or os.environ.get("SPLUNK_TOKEN")
        self.search_query = search_query or os.environ.get(
            "SPLUNK_SEARCH_QUERY", "search index=notable | head 100"
        )
        self.transport = transport
        self.timeout = timeout
        if mapping_config is None:
            self._config = SPLUNK_MAPPING
        elif isinstance(mapping_config, FieldMappingConfig):
            self._config = mapping_config
        else:
            self._config = load_mapping_config(mapping_config)
        self.source_name = source_name or self._config.source_name

    def get_mapping_config(self) -> FieldMappingConfig:
        return self._config

    def _parse_json_text(self, text: str) -> list[dict[str, Any]]:
        stripped = text.strip()
        if not stripped:
            return []
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return [dict(item) for item in parsed if isinstance(item, dict)]
            if isinstance(parsed, dict):
                if isinstance(parsed.get("results"), list):
                    return [dict(item) for item in parsed["results"] if isinstance(item, dict)]
                return [parsed]
        except json.JSONDecodeError:
            pass

        records: list[dict[str, Any]] = []
        for line in stripped.splitlines():
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if isinstance(obj, dict):
                records.append(obj)
        return records

    def _load_file(self, path: Path) -> list[dict[str, Any]]:
        if path.suffix.lower() == ".csv":
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
            return [
                {k.strip(): (None if v == "" else v.strip()) for k, v in row.items()}
                for row in df.to_dict(orient="records")
            ]
        return self._parse_json_text(path.read_text(encoding="utf-8"))

    def _fetch_api(self) -> list[dict[str, Any]]:
        if not self.base_url or not self.token:
            raise ValueError(
                "Splunk REST API mode requires SPLUNK_BASE_URL and SPLUNK_TOKEN environment variables."
            )
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        with httpx.Client(
            base_url=self.base_url.rstrip("/"),
            headers=headers,
            transport=self.transport,
            timeout=self.timeout,
        ) as client:
            resp = client.post(
                "/services/search/jobs/export",
                data={"search": self.search_query, "output_mode": "json"},
            )
            resp.raise_for_status()
            return self._parse_json_text(resp.text)

    def load(self) -> list[dict[str, Any]]:
        if self.path is not None:
            return self._load_file(self.path)
        return self._fetch_api()

    def to_canonical_raw(self, record: Mapping[str, Any]) -> dict[str, Any]:
        # Unwrap Splunk export {"result": {...}} envelope if present
        raw = dict(record["result"]) if isinstance(record.get("result"), Mapping) else dict(record)
        if not any(raw.get(k) for k in ("event_id", "notable_id", "sid", "_cd")):
            seed = f"{raw.get('rule_name', '')}|{raw.get('host', '')}|{raw.get('_time', '')}"
            raw["event_id"] = "SPL-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:10].upper()
        return raw

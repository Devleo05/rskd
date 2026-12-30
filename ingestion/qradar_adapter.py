"""IBM QRadar offenses/events adapter (JSON export & QRadar REST API)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

import httpx

from ingestion.base_adapter import BaseAdapter
from normalization.field_mapper import FieldMappingConfig, load_mapping_config

QRADAR_MAPPING = FieldMappingConfig(
    source_name="IBM QRadar",
    severity_scale="qradar",
    field_map={
        "event_id": ["offense_id", "id", "event_id"],
        "event_type": ["offense_type", "category", "event_type"],
        "severity": ["magnitude", "severity"],
        "source_ip": ["sourceip", "offense_source", "source_ip"],
        "destination_ip": ["destinationip", "destination_ip"],
        "timestamp": ["start_time", "timestamp"],
        "asset": ["asset", "log_source", "offense_source", "sourceip"],
        "description": ["description", "offense_description"],
        "risk_score": ["risk_score"],
        "status": ["status"],
        "opened": ["start_time", "opened"],
        "closed": ["close_time", "closed"],
        "owner": ["assigned_to", "owner"],
    },
    defaults={"event_type": "QRadar Offense"},
)


class QRadarAdapter(BaseAdapter):
    """Ingests IBM QRadar offenses/events from JSON exports or QRadar REST API."""

    source_name = "IBM QRadar"

    def __init__(
        self,
        path: Path | str | None = None,
        *,
        base_url: str | None = None,
        sec_token: str | None = None,
        endpoint: str = "/api/siem/offenses",
        mapping_config: FieldMappingConfig | Mapping[str, Any] | Path | str | None = None,
        source_name: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.path = Path(path) if path is not None else None
        self.base_url = base_url or os.environ.get("QRADAR_BASE_URL")
        self.sec_token = sec_token or os.environ.get("QRADAR_SEC_TOKEN")
        self.endpoint = endpoint
        self.transport = transport
        self.timeout = timeout
        if mapping_config is None:
            self._config = QRADAR_MAPPING
        elif isinstance(mapping_config, FieldMappingConfig):
            self._config = mapping_config
        else:
            self._config = load_mapping_config(mapping_config)
        self.source_name = source_name or self._config.source_name

    def get_mapping_config(self) -> FieldMappingConfig:
        return self._config

    def _parse_payload(self, parsed: Any) -> list[dict[str, Any]]:
        if isinstance(parsed, list):
            return [dict(item) for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            for key in ("offenses", "events", "results"):
                if isinstance(parsed.get(key), list):
                    return [dict(item) for item in parsed[key] if isinstance(item, dict)]
            return [parsed]
        return []

    def _load_file(self, path: Path) -> list[dict[str, Any]]:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            return []
        try:
            return self._parse_payload(json.loads(text))
        except json.JSONDecodeError:
            return [json.loads(line) for line in text.splitlines() if line.strip()]

    def _fetch_api(self) -> list[dict[str, Any]]:
        if not self.base_url or not self.sec_token:
            raise ValueError(
                "QRadar REST API mode requires QRADAR_BASE_URL and QRADAR_SEC_TOKEN environment variables."
            )
        headers = {
            "SEC": self.sec_token,
            "Accept": "application/json",
            "Version": "14.0",
        }
        with httpx.Client(
            base_url=self.base_url.rstrip("/"),
            headers=headers,
            transport=self.transport,
            timeout=self.timeout,
        ) as client:
            resp = client.get(self.endpoint)
            resp.raise_for_status()
            return self._parse_payload(resp.json())

    def load(self) -> list[dict[str, Any]]:
        if self.path is not None:
            return self._load_file(self.path)
        return self._fetch_api()

    def to_canonical_raw(self, record: Mapping[str, Any]) -> dict[str, Any]:
        raw = dict(record)
        oid = raw.get("offense_id") or raw.get("id")
        if oid is not None:
            raw["offense_id"] = f"QR-{oid}" if not str(oid).startswith("QR-") else str(oid)
        else:
            seed = f"{raw.get('description', '')}|{raw.get('sourceip', '')}|{raw.get('start_time', '')}"
            raw["offense_id"] = "QR-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:10].upper()

        # Scale QRadar 0–10 magnitude to canonical 0–100 risk_score if not explicitly provided
        if raw.get("risk_score") is None and raw.get("magnitude") is not None:
            try:
                raw["risk_score"] = min(100.0, max(0.0, float(raw["magnitude"]) * 10.0))
            except (TypeError, ValueError):
                pass
        return raw

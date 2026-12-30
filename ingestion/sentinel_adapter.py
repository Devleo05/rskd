"""Microsoft Sentinel alert/incident adapter (JSON export & Azure Log Analytics API)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

import httpx

from ingestion.base_adapter import BaseAdapter
from normalization.field_mapper import FieldMappingConfig, load_mapping_config

SENTINEL_MAPPING = FieldMappingConfig(
    source_name="Microsoft Sentinel",
    severity_scale="sentinel",
    field_map={
        "event_id": ["SystemAlertId", "IncidentId", "id", "event_id"],
        "event_type": ["AlertName", "Title", "event_type"],
        "severity": ["Severity", "severity"],
        "source_ip": ["IPAddress", "SourceIP", "src_ip", "source_ip"],
        "destination_ip": ["DestinationIP", "dest_ip", "destination_ip"],
        "timestamp": ["TimeGenerated", "CreatedTimeUtc", "timestamp"],
        "asset": ["CompromisedEntity", "Asset", "HostName", "asset"],
        "description": ["Description", "AlertName", "Title", "description"],
        "status": ["Status", "status"],
        "opened": ["TimeGenerated", "CreatedTimeUtc", "opened"],
        "closed": ["ClosedTimeUtc", "closed"],
        "owner": ["Owner", "AssignedTo", "owner"],
    },
    defaults={"event_type": "Sentinel Security Alert"},
)


class SentinelAdapter(BaseAdapter):
    """Ingests Microsoft Sentinel alerts/incidents from JSON exports or Azure REST APIs."""

    source_name = "Microsoft Sentinel"

    def __init__(
        self,
        path: Path | str | None = None,
        *,
        workspace_id: str | None = None,
        access_token: str | None = None,
        api_url: str | None = None,
        kql_query: str | None = None,
        mapping_config: FieldMappingConfig | Mapping[str, Any] | Path | str | None = None,
        source_name: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.path = Path(path) if path is not None else None
        self.workspace_id = workspace_id or os.environ.get("SENTINEL_WORKSPACE_ID")
        self.access_token = access_token or os.environ.get("SENTINEL_ACCESS_TOKEN")
        self.api_url = api_url or os.environ.get("SENTINEL_API_URL")
        self.kql_query = kql_query or os.environ.get(
            "SENTINEL_KQL_QUERY", "SecurityAlert | take 100"
        )
        self.transport = transport
        self.timeout = timeout
        if mapping_config is None:
            self._config = SENTINEL_MAPPING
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
            # Azure Log Analytics query response: {"tables": [{"columns": [...], "rows": [...]}]}
            if isinstance(parsed.get("tables"), list) and parsed["tables"]:
                rows_out: list[dict[str, Any]] = []
                for table in parsed["tables"]:
                    cols = [c["name"] for c in table.get("columns", [])]
                    for row in table.get("rows", []):
                        rows_out.append(dict(zip(cols, row)))
                return rows_out
            # Azure ARM Sentinel Incidents response: {"value": [...]}
            if isinstance(parsed.get("value"), list):
                return [dict(item) for item in parsed["value"] if isinstance(item, dict)]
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
        if not self.access_token or (not self.workspace_id and not self.api_url):
            raise ValueError(
                "Sentinel REST API mode requires SENTINEL_ACCESS_TOKEN and "
                "SENTINEL_WORKSPACE_ID (or SENTINEL_API_URL) environment variables."
            )
        url = (
            self.api_url
            or f"https://api.loganalytics.io/v1/workspaces/{self.workspace_id}/query"
        )
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        with httpx.Client(headers=headers, transport=self.transport, timeout=self.timeout) as client:
            resp = client.post(url, json={"query": self.kql_query})
            resp.raise_for_status()
            return self._parse_payload(resp.json())

    def load(self) -> list[dict[str, Any]]:
        if self.path is not None:
            return self._load_file(self.path)
        return self._fetch_api()

    def to_canonical_raw(self, record: Mapping[str, Any]) -> dict[str, Any]:
        # Flatten Azure ARM incident {"id": ..., "properties": {...}} structure if present
        if isinstance(record.get("properties"), Mapping):
            merged = dict(record["properties"])
            merged.setdefault("id", record.get("name") or record.get("id"))
        else:
            merged = dict(record)
        if not any(merged.get(k) for k in ("SystemAlertId", "IncidentId", "id", "event_id")):
            seed = f"{merged.get('AlertName', '')}|{merged.get('CompromisedEntity', '')}|{merged.get('TimeGenerated', '')}"
            merged["SystemAlertId"] = "SEN-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:10].upper()
        return merged

"""CSV ingestion adapter with built-in preset for rskd data/findings.csv."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from ingestion.base_adapter import BaseAdapter
from normalization.field_mapper import FieldMappingConfig, load_mapping_config

RSKD_FINDINGS_CSV_MAPPING = FieldMappingConfig(
    source_name="CSV Findings",
    severity_scale="auto",
    field_map={
        "event_id": ["id", "event_id", "finding_id"],
        "source": ["source", "scanner", "tool"],
        "event_type": ["event_type", "category", "type"],
        "severity": ["severity", "sev", "priority", "cvss"],
        "source_ip": ["source_ip", "src_ip", "ip"],
        "destination_ip": ["destination_ip", "dest_ip", "dst_ip"],
        "timestamp": ["timestamp", "opened", "detected_at", "created_at"],
        "asset": ["asset", "host", "hostname", "target"],
        "description": ["description", "title", "summary", "finding"],
        "risk_score": ["risk_score", "score"],
        "status": ["status", "state"],
        "opened": ["opened", "created_at", "detected_at"],
        "due": ["due", "due_date", "sla_due"],
        "closed": ["closed", "closed_at", "resolved_at"],
        "owner": ["owner", "assignee"],
    },
    defaults={
        "event_type": "Security Finding",
        "asset": "Enterprise Asset",
        "description": "Imported security finding",
    },
)


class CsvAdapter(BaseAdapter):
    """Loads arbitrary CSV security exports via pandas with declarative mapping."""

    def __init__(
        self,
        path: Path | str,
        *,
        mapping_config: FieldMappingConfig | Mapping[str, Any] | Path | str | None = None,
        source_name: str | None = None,
    ) -> None:
        self.path = Path(path)
        if mapping_config is None:
            self._config = RSKD_FINDINGS_CSV_MAPPING
        elif isinstance(mapping_config, FieldMappingConfig):
            self._config = mapping_config
        else:
            self._config = load_mapping_config(mapping_config)
        self.source_name = source_name or self._config.source_name

    def get_mapping_config(self) -> FieldMappingConfig:
        return self._config

    def load(self) -> list[dict[str, Any]]:
        df = pd.read_csv(self.path, dtype=str, keep_default_na=False)
        records: list[dict[str, Any]] = []
        for row in df.to_dict(orient="records"):
            cleaned = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in row.items()}
            records.append({k: (None if v == "" else v) for k, v in cleaned.items()})
        return records

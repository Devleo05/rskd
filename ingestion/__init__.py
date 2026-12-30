"""Pluggable file, log, and SIEM ingestion layer for rskd."""
from pathlib import Path
from typing import Any, Mapping

from ingestion.base_adapter import BaseAdapter, IngestionPipeline, IngestionReport
from ingestion.csv_adapter import CsvAdapter, RSKD_FINDINGS_CSV_MAPPING
from ingestion.json_adapter import DEFAULT_JSON_MAPPING, JsonAdapter
from ingestion.qradar_adapter import QRADAR_MAPPING, QRadarAdapter
from ingestion.sentinel_adapter import SENTINEL_MAPPING, SentinelAdapter
from ingestion.splunk_adapter import SPLUNK_MAPPING, SplunkAdapter
from ingestion.syslog_adapter import DEFAULT_SYSLOG_MAPPING, SyslogAdapter, parse_syslog_line
from normalization.field_mapper import FieldMappingConfig

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    "csv": CsvAdapter,
    "json": JsonAdapter,
    "ndjson": JsonAdapter,
    "syslog": SyslogAdapter,
    "cef": SyslogAdapter,
    "leef": SyslogAdapter,
    "splunk": SplunkAdapter,
    "sentinel": SentinelAdapter,
    "qradar": QRadarAdapter,
}


def get_adapter(
    fmt: str,
    path: Path | str | None = None,
    *,
    mapping_config: FieldMappingConfig | Mapping[str, Any] | Path | str | None = None,
    source_name: str | None = None,
) -> BaseAdapter:
    """Instantiate an ingestion adapter by format name."""
    key = fmt.strip().lower()
    if key not in ADAPTER_REGISTRY:
        raise ValueError(f"Unsupported ingestion format {fmt!r}. Supported: {sorted(ADAPTER_REGISTRY)}")
    adapter_cls = ADAPTER_REGISTRY[key]
    return adapter_cls(path, mapping_config=mapping_config, source_name=source_name)  # type: ignore[call-arg]


__all__ = [
    "ADAPTER_REGISTRY",
    "BaseAdapter",
    "CsvAdapter",
    "DEFAULT_JSON_MAPPING",
    "DEFAULT_SYSLOG_MAPPING",
    "IngestionPipeline",
    "IngestionReport",
    "JsonAdapter",
    "QRADAR_MAPPING",
    "QRadarAdapter",
    "RSKD_FINDINGS_CSV_MAPPING",
    "SENTINEL_MAPPING",
    "SPLUNK_MAPPING",
    "SentinelAdapter",
    "SplunkAdapter",
    "SyslogAdapter",
    "get_adapter",
    "parse_syslog_line",
]

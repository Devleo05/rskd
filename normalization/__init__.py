"""Canonical security schema, field/severity mapping, validation, and deduplication."""
from normalization.canonical_schema import CanonicalSecurityEvent, events_to_findings_df
from normalization.deduplicator import compute_fingerprint, deduplicate_events
from normalization.field_mapper import (
    FieldMappingConfig,
    load_mapping_config,
    map_record,
    map_records,
    normalize_asset_name,
    normalize_timestamp,
)
from normalization.severity_mapper import (
    CANONICAL_SEVERITIES,
    CanonicalSeverity,
    map_cvss_severity,
    map_priority_code,
    map_qradar_magnitude,
    map_sentinel_severity,
    map_splunk_risk_score,
    normalize_severity,
    severity_to_default_risk_score,
)
from normalization.validator import RejectedRecord, ValidationResult, validate_records

__all__ = [
    "CANONICAL_SEVERITIES",
    "CanonicalSecurityEvent",
    "CanonicalSeverity",
    "FieldMappingConfig",
    "RejectedRecord",
    "ValidationResult",
    "compute_fingerprint",
    "deduplicate_events",
    "events_to_findings_df",
    "load_mapping_config",
    "map_cvss_severity",
    "map_priority_code",
    "map_qradar_magnitude",
    "map_record",
    "map_records",
    "map_sentinel_severity",
    "map_splunk_risk_score",
    "normalize_asset_name",
    "normalize_severity",
    "normalize_timestamp",
    "severity_to_default_risk_score",
    "validate_records",
]

from datetime import date, datetime, timezone
from pathlib import Path
import pytest
import pandas as pd

import analytics
from kpis import SLA_DAYS
from normalization import (
    CanonicalSecurityEvent,
    FieldMappingConfig,
    compute_fingerprint,
    deduplicate_events,
    events_to_findings_df,
    load_mapping_config,
    map_cvss_severity,
    map_priority_code,
    map_qradar_magnitude,
    map_record,
    map_sentinel_severity,
    map_splunk_risk_score,
    normalize_asset_name,
    normalize_severity,
    normalize_timestamp,
    validate_records,
)


# ------------------------------------------------------- Severity Mapping ---

def test_cvss_severity_scale():
    assert map_cvss_severity(0.0) == "Info"
    assert map_cvss_severity(2.5) == "Low"
    assert map_cvss_severity(4.0) == "Medium"
    assert map_cvss_severity(6.9) == "Medium"
    assert map_cvss_severity(7.0) == "High"
    assert map_cvss_severity(8.9) == "High"
    assert map_cvss_severity(9.0) == "Critical"
    assert map_cvss_severity(10.0) == "Critical"
    with pytest.raises(ValueError):
        map_cvss_severity(-0.1)
    with pytest.raises(ValueError):
        map_cvss_severity(10.1)


def test_splunk_risk_score_scale():
    assert map_splunk_risk_score(0) == "Info"
    assert map_splunk_risk_score(19) == "Info"
    assert map_splunk_risk_score(20) == "Low"
    assert map_splunk_risk_score(40) == "Medium"
    assert map_splunk_risk_score(60) == "High"
    assert map_splunk_risk_score(85) == "Critical"
    assert map_splunk_risk_score(100) == "Critical"
    with pytest.raises(ValueError):
        map_splunk_risk_score(-1)
    with pytest.raises(ValueError):
        map_splunk_risk_score(105)


def test_qradar_magnitude_scale():
    assert map_qradar_magnitude(1) == "Info"
    assert map_qradar_magnitude(2) == "Low"
    assert map_qradar_magnitude(5) == "Medium"
    assert map_qradar_magnitude(8) == "High"
    assert map_qradar_magnitude(9) == "Critical"
    assert map_qradar_magnitude(10) == "Critical"
    with pytest.raises(ValueError):
        map_qradar_magnitude(11)


def test_sentinel_and_priority_scales():
    assert map_sentinel_severity("Informational") == "Info"
    assert map_sentinel_severity("low") == "Low"
    assert map_sentinel_severity("Medium") == "Medium"
    assert map_sentinel_severity("HIGH") == "High"
    assert map_sentinel_severity("Critical") == "Critical"

    assert map_priority_code("P0") == "Critical"
    assert map_priority_code("p1") == "High"
    assert map_priority_code("P2") == "Medium"
    assert map_priority_code("P3") == "Low"
    assert map_priority_code("P4") == "Info"
    assert map_priority_code("SEV-2") == "High"

    assert normalize_severity("P0", scale="auto") == "Critical"
    assert normalize_severity(85, scale="splunk") == "Critical"
    assert normalize_severity(8, scale="qradar") == "High"
    assert normalize_severity("Informational", scale="sentinel") == "Info"
    assert normalize_severity(9.8, scale="cvss") == "Critical"

    with pytest.raises(ValueError):
        normalize_severity("UnknownLevel")
    with pytest.raises(ValueError):
        normalize_severity(None)


# ------------------------------------------------- Timestamp & Field Map ---

def test_timezone_normalization_to_utc_iso():
    # +05:30 offset -> UTC
    assert normalize_timestamp("2026-06-15T15:30:00+05:30") == "2026-06-15T10:00:00Z"
    # -04:00 offset -> UTC
    assert normalize_timestamp("2026-06-15T06:00:00-04:00") == "2026-06-15T10:00:00Z"
    # Already UTC Z
    assert normalize_timestamp("2026-06-15T10:00:00Z") == "2026-06-15T10:00:00Z"
    # Naive datetime treated as UTC
    assert normalize_timestamp(datetime(2026, 6, 15, 10, 0, 0)) == "2026-06-15T10:00:00Z"
    # Epoch seconds and milliseconds
    epoch_s = int(datetime(2026, 6, 15, 10, 0, 0, tzinfo=timezone.utc).timestamp())
    assert normalize_timestamp(epoch_s) == "2026-06-15T10:00:00Z"
    assert normalize_timestamp(epoch_s * 1000) == "2026-06-15T10:00:00Z"

    with pytest.raises(ValueError):
        normalize_timestamp("not-a-timestamp")


def test_asset_normalization_and_aliases():
    aliases = {"web-01.corp.local": "Customer web portal", "10.0.1.5": "Public REST API"}
    assert normalize_asset_name("  web-01.corp.local.  ", aliases=aliases) == "Customer web portal"
    assert normalize_asset_name("10.0.1.5", aliases=aliases) == "Public REST API"
    assert normalize_asset_name("  Active   Directory  ") == "Active Directory"


def test_declarative_yaml_and_dict_field_mapping(tmp_path: Path):
    yaml_cfg = tmp_path / "splunk_map.yaml"
    yaml_cfg.write_text(
        """
source_name: Splunk
severity_scale: splunk
field_map:
  event_id: notable_id
  event_type: rule_name
  source_ip: [src_ip, src]
  destination_ip: dest_ip
  timestamp: _time
  asset: host
  description: rule_description
  risk_score: risk_score
asset_aliases:
  prod-web-01.internal: Customer web portal
""".strip(),
        encoding="utf-8",
    )
    config = load_mapping_config(yaml_cfg)
    raw = {
        "notable_id": "SPL-1001",
        "rule_name": "Brute Force Detected",
        "src_ip": "192.168.1.44",
        "dest_ip": "10.0.0.12",
        "_time": "2026-08-01T14:30:00+02:00",
        "host": "prod-web-01.internal.",
        "rule_description": "Multiple failed SSH logins",
        "risk_score": 85,
    }
    mapped = map_record(raw, config)
    assert mapped["source"] == "Splunk"
    assert mapped["severity"] == "Critical"
    assert mapped["timestamp"] == "2026-08-01T12:30:00Z"
    assert mapped["asset"] == "Customer web portal"
    assert mapped["source_ip"] == "192.168.1.44"

    # Sentinel dict config (no numeric risk_score -> auto-populated default)
    sentinel_cfg = FieldMappingConfig(
        source_name="Microsoft Sentinel",
        severity_scale="sentinel",
        field_map={
            "event_id": "SystemAlertId",
            "event_type": "AlertName",
            "severity": "Severity",
            "source_ip": "IPAddress",
            "timestamp": "TimeGenerated",
            "asset": "CompromisedEntity",
            "description": "Description",
        },
    )
    sentinel_mapped = map_record(
        {
            "SystemAlertId": "SEN-42",
            "AlertName": "Impossible Travel",
            "Severity": "High",
            "IPAddress": "198.51.100.9",
            "TimeGenerated": "2026-08-02T09:00:00Z",
            "CompromisedEntity": "Active Directory",
            "Description": "Sign-in from two distant geos",
        },
        sentinel_cfg,
    )
    assert sentinel_mapped["severity"] == "High"
    assert sentinel_mapped["risk_score"] == 70.0


# ---------------------------------------------- Validation & Quarantine ---

def test_validator_separates_valid_and_quarantined_records():
    batch = [
        {
            "event_id": "EVT-1",
            "source": "Splunk",
            "event_type": "Malware",
            "severity": "High",
            "source_ip": "192.168.1.10",
            "destination_ip": "10.0.0.5",
            "timestamp": "2026-08-10T08:00:00+00:00",
            "asset": "Employee endpoints",
            "description": "Suspicious binary execution",
            "risk_score": 75.0,
        },
        {
            # Malformed: bad IP, risk_score > 100, invalid severity, missing description
            "event_id": "EVT-BAD",
            "source": "QRadar",
            "event_type": "Anomaly",
            "severity": "BogusLevel",
            "source_ip": "999.999.999.999",
            "timestamp": "bad-date",
            "asset": "VPN gateway",
            "risk_score": 150.0,
        },
    ]

    result = validate_records(batch)
    assert result.total_count == 2
    assert result.valid_count == 1
    assert result.rejected_count == 1

    valid_ev = result.valid[0]
    dumped = valid_ev.model_dump()
    assert dumped["timestamp"] == "2026-08-10T08:00:00Z"
    assert dumped["severity"] == "High"

    rejected = result.rejected[0]
    assert rejected.index == 1
    error_fields = {e["field"] for e in rejected.errors}
    assert {"severity", "source_ip", "timestamp", "description", "risk_score"}.issubset(error_fields)


# --------------------------------------------------------- Deduplication ---

def test_deduplication_fingerprint_and_upsert_merge():
    ev1 = CanonicalSecurityEvent(
        event_id="SPL-1",
        source="Splunk",
        event_type="Credential Stuffing",
        severity="Medium",
        source_ip="192.168.1.50",
        timestamp="2026-09-01T08:00:00Z",
        asset="Public REST API",
        description="Repeated login failures",
        risk_score=55.0,
        status="Open",
        opened="2026-09-01T08:00:00Z",
    )
    # Same logical event later the same day with whitespace/case differences & escalation + closure
    ev2 = CanonicalSecurityEvent(
        event_id="SPL-2",
        source="  splunk ",
        event_type="credential   stuffing",
        severity="High",
        destination_ip="10.1.2.3",
        timestamp="2026-09-01T14:30:00Z",
        asset="public rest api",
        description="  Repeated   login failures ",
        risk_score=78.0,
        status="Closed",
        opened="2026-09-01T08:00:00Z",
        closed="2026-09-01T15:00:00Z",
        owner="IT Operations Lead",
    )
    # Distinct event on a different day
    ev3 = CanonicalSecurityEvent(
        event_id="SPL-3",
        source="Splunk",
        event_type="Credential Stuffing",
        severity="Medium",
        timestamp="2026-09-02T08:00:00Z",
        asset="Public REST API",
        description="Repeated login failures",
        risk_score=55.0,
    )

    assert compute_fingerprint(ev1) == compute_fingerprint(ev2)
    assert compute_fingerprint(ev1) != compute_fingerprint(ev3)

    deduped = deduplicate_events([ev2, ev3], existing=[ev1])
    assert len(deduped) == 2

    merged = next(e for e in deduped if e.event_id == "SPL-1")
    assert merged.occurrence_count == 2
    assert merged.severity == "High"
    assert merged.risk_score == 78.0
    assert merged.first_seen == datetime(2026, 9, 1, 8, 0, tzinfo=timezone.utc)
    assert merged.last_seen == datetime(2026, 9, 1, 14, 30, tzinfo=timezone.utc)
    assert merged.status == "Closed"
    assert merged.owner == "IT Operations Lead"
    assert merged.source_ip == "192.168.1.50"
    assert merged.destination_ip == "10.1.2.3"
    assert merged.fingerprint is not None and len(merged.fingerprint) == 64


# ------------------------------------ Projection to analytics.py DataFrame ---

def test_events_to_findings_df_integrates_with_analytics():
    events = [
        CanonicalSecurityEvent(
            event_id="F-NORM-1",
            source="Splunk",
            event_type="Unpatched CVE",
            severity="High",
            timestamp="2026-09-01T10:00:00Z",
            asset="Customer web portal",
            description="Critical OpenSSL patch missing",
            risk_score=75.0,
            closed="2026-09-11T10:00:00Z",
            owner="Engineering Lead",
        ),
        CanonicalSecurityEvent(
            event_id="F-NORM-2",
            source="Microsoft Sentinel",
            event_type="Privilege Escalation",
            severity="Critical",
            timestamp="2026-09-05T12:00:00Z",
            asset="Active Directory",
            description="Suspicious admin group addition",
            risk_score=92.0,
        ),
    ]

    findings_df = events_to_findings_df(events)
    assert list(findings_df.columns) == ["id", "source", "severity", "opened", "due", "closed", "owner"]
    assert len(findings_df) == 2
    # Due date derived from kpis.SLA_DAYS when omitted
    assert (findings_df.loc[0, "due"] - findings_df.loc[0, "opened"]).days == SLA_DAYS["High"]
    assert (findings_df.loc[1, "due"] - findings_df.loc[1, "opened"]).days == SLA_DAYS["Critical"]
    assert findings_df.loc[1, "owner"] == "Unassigned"

    # Feeds directly into analytics.compute_dashboard_metrics without error
    empty_risks = pd.DataFrame(
        columns=["id", "asset", "threat", "iso_ref", "likelihood", "impact", "inherent_score",
                 "owner", "treatment", "residual_likelihood", "residual_impact", "residual_score", "status"]
    )
    empty_phish = pd.DataFrame(columns=["campaign_date", "sent", "clicked", "reported"])
    empty_patch = pd.DataFrame(columns=["asset_class", "patch_released", "patch_applied"])

    metrics = analytics.compute_dashboard_metrics(
        empty_risks, findings_df, empty_phish, empty_patch, as_of_date=date(2026, 9, 20)
    )
    assert metrics["sla_now"] == 100.0
    assert metrics["mttr_high_now"] == 10.0
    assert metrics["aging"]["Critical"][0] == 1  # F-NORM-2 open 15 days -> 0-30 days bucket

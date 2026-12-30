from datetime import date
import json
from pathlib import Path

import httpx
import pandas as pd
import pytest

import analytics
from ingestion import (
    IngestionPipeline,
    QRadarAdapter,
    SentinelAdapter,
    SplunkAdapter,
    get_adapter,
)
from normalization import events_to_findings_df

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"


# ----------------------------------------------------------- File Exports ---

def test_splunk_sentinel_qradar_file_exports_and_kpi_integration():
    splunk_report = IngestionPipeline(get_adapter("splunk", FIXTURES / "splunk_notables.json")).run()
    sentinel_report = IngestionPipeline(get_adapter("sentinel", FIXTURES / "sentinel_alerts.json")).run()
    qradar_report = IngestionPipeline(get_adapter("qradar", FIXTURES / "qradar_offenses.json")).run()

    assert splunk_report.rejected_count == 0 and splunk_report.valid_count == 2
    assert sentinel_report.rejected_count == 0 and sentinel_report.valid_count == 2
    assert qradar_report.rejected_count == 0 and qradar_report.valid_count == 2

    # Splunk severity mapping (85 -> Critical, 68 -> High)
    spl_by_id = {e.event_id: e for e in splunk_report.events}
    assert spl_by_id["SPL-NOTABLE-101"].severity == "Critical"
    assert spl_by_id["SPL-NOTABLE-101"].source_ip == "192.168.10.45"
    assert spl_by_id["SPL-NOTABLE-102"].severity == "High"

    # Sentinel severity mapping (High -> High, Informational -> Info)
    sen_by_id = {e.event_id: e for e in sentinel_report.events}
    assert sen_by_id["SEN-201"].severity == "High"
    assert sen_by_id["SEN-201"].asset == "Active Directory"
    assert sen_by_id["SEN-202"].severity == "Info"

    # QRadar severity mapping (magnitude 8 -> High, 9 -> Critical; risk_score = magnitude * 10)
    qr_by_id = {e.event_id: e for e in qradar_report.events}
    assert qr_by_id["QR-4001"].severity == "High"
    assert qr_by_id["QR-4001"].risk_score == 80.0
    assert qr_by_id["QR-4002"].severity == "Critical"
    assert qr_by_id["QR-4002"].risk_score == 90.0

    # Combine all three SIEM feeds into analytics.compute_dashboard_metrics()
    all_events = splunk_report.events + sentinel_report.events + qradar_report.events
    findings_df = events_to_findings_df(all_events)
    risks = pd.read_csv(ROOT / "data/risks.csv")
    phishing = pd.read_csv(ROOT / "data/phishing.csv", parse_dates=["campaign_date"])
    patching = pd.read_csv(ROOT / "data/patching.csv", parse_dates=["patch_released", "patch_applied"])

    metrics = analytics.compute_dashboard_metrics(
        risks, findings_df, phishing, patching, as_of_date=date(2026, 9, 20)
    )
    # 3 resolved events (SPL-NOTABLE-101 in 3d <= 7d; SEN-201 in 10d <= 30d; QR-4001 in 10d <= 30d)
    assert metrics["sla_now"] == 100.0
    assert metrics["mttr_high_now"] == 10.0
    assert metrics["aging"]["Critical"][0] == 1  # QR-4002 open 6 days
    assert metrics["aging"]["High"][0] == 1      # SPL-NOTABLE-102 open 10 days


def test_splunk_csv_export_mode(tmp_path: Path):
    csv_path = tmp_path / "splunk_export.csv"
    csv_path.write_text(
        "notable_id,rule_name,risk_score,src_ip,dest_ip,_time,host,rule_description\n"
        "SPL-CSV-1,Port Scan,45,192.168.1.99,10.0.0.2,2026-09-05T11:00:00Z,Office network / Wi-Fi,Horizontal port sweep\n",
        encoding="utf-8",
    )
    report = IngestionPipeline(SplunkAdapter(csv_path)).run()
    assert report.valid_count == 1
    assert report.events[0].severity == "Medium"
    assert report.events[0].source == "Splunk"


# -------------------------------------------- Mocked REST API Ingestion ---

def test_splunk_rest_api_mock_transport(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SPLUNK_BASE_URL", "https://splunk.internal.local:8089")
    monkeypatch.setenv("SPLUNK_TOKEN", "test-splunk-token")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/services/search/jobs/export"
        assert request.headers["Authorization"] == "Bearer test-splunk-token"
        payload = {
            "result": {
                "notable_id": "SPL-API-1",
                "rule_name": "Ransomware Canary Triggered",
                "rule_description": "Canary file modified on file share",
                "risk_score": 95,
                "src_ip": "10.10.10.5",
                "_time": "2026-09-15T06:00:00Z",
                "host": "Backup infrastructure",
            }
        }
        return httpx.Response(200, text=json.dumps(payload) + "\n")

    adapter = SplunkAdapter(transport=httpx.MockTransport(handler))
    report = IngestionPipeline(adapter).run()
    assert report.valid_count == 1
    assert report.events[0].event_id == "SPL-API-1"
    assert report.events[0].severity == "Critical"


def test_sentinel_rest_api_mock_transport(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SENTINEL_WORKSPACE_ID", "ws-12345")
    monkeypatch.setenv("SENTINEL_ACCESS_TOKEN", "test-azure-token")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/workspaces/ws-12345/query"
        assert request.headers["Authorization"] == "Bearer test-azure-token"
        log_analytics_response = {
            "tables": [
                {
                    "name": "PrimaryResult",
                    "columns": [
                        {"name": "SystemAlertId", "type": "string"},
                        {"name": "AlertName", "type": "string"},
                        {"name": "Description", "type": "string"},
                        {"name": "Severity", "type": "string"},
                        {"name": "IPAddress", "type": "string"},
                        {"name": "TimeGenerated", "type": "datetime"},
                        {"name": "CompromisedEntity", "type": "string"},
                    ],
                    "rows": [
                        [
                            "SEN-API-9",
                            "OAuth Consent Grant",
                            "Suspicious third-party app granted Mail.Read",
                            "High",
                            "198.51.100.33",
                            "2026-09-16T12:00:00Z",
                            "Email platform",
                        ]
                    ],
                }
            ]
        }
        return httpx.Response(200, json=log_analytics_response)

    adapter = SentinelAdapter(transport=httpx.MockTransport(handler))
    report = IngestionPipeline(adapter).run()
    assert report.valid_count == 1
    assert report.events[0].event_id == "SEN-API-9"
    assert report.events[0].severity == "High"
    assert report.events[0].asset == "Email platform"


def test_qradar_rest_api_mock_transport(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("QRADAR_BASE_URL", "https://qradar.internal.local")
    monkeypatch.setenv("QRADAR_SEC_TOKEN", "test-qradar-sec")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/siem/offenses"
        assert request.headers["SEC"] == "test-qradar-sec"
        return httpx.Response(
            200,
            json=[
                {
                    "id": 777,
                    "offense_type": "Malware C2",
                    "magnitude": 9,
                    "sourceip": "10.0.8.14",
                    "destinationip": "198.51.100.200",
                    "start_time": "2026-09-17T03:00:00Z",
                    "asset": "Employee endpoints",
                    "description": "Beaconing to known C2 infrastructure",
                    "status": "OPEN",
                }
            ],
        )

    adapter = QRadarAdapter(transport=httpx.MockTransport(handler))
    report = IngestionPipeline(adapter).run()
    assert report.valid_count == 1
    assert report.events[0].event_id == "QR-777"
    assert report.events[0].severity == "Critical"
    assert report.events[0].risk_score == 90.0


def test_siem_adapters_require_env_credentials_in_api_mode(monkeypatch: pytest.MonkeyPatch):
    for var in (
        "SPLUNK_BASE_URL",
        "SPLUNK_TOKEN",
        "SENTINEL_WORKSPACE_ID",
        "SENTINEL_ACCESS_TOKEN",
        "SENTINEL_API_URL",
        "QRADAR_BASE_URL",
        "QRADAR_SEC_TOKEN",
    ):
        monkeypatch.delenv(var, raising=False)

    with pytest.raises(ValueError, match="SPLUNK_BASE_URL"):
        SplunkAdapter().fetch()
    with pytest.raises(ValueError, match="SENTINEL_ACCESS_TOKEN"):
        SentinelAdapter().fetch()
    with pytest.raises(ValueError, match="QRADAR_BASE_URL"):
        QRadarAdapter().fetch()

from datetime import date
import json
from pathlib import Path
import subprocess
import sys

import pandas as pd

import analytics
from ingestion import (
    CsvAdapter,
    IngestionPipeline,
    JsonAdapter,
    SyslogAdapter,
    get_adapter,
)
from normalization import events_to_findings_df

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"


def test_csv_adapter_rskd_findings_preset():
    adapter = CsvAdapter(ROOT / "data" / "findings.csv")
    report = IngestionPipeline(adapter).run()
    assert report.raw_count > 0
    assert report.rejected_count == 0
    assert report.valid_count == report.raw_count
    df = events_to_findings_df(report.events)
    assert list(df.columns) == ["id", "source", "severity", "opened", "due", "closed", "owner"]


def test_csv_adapter_custom_file_dedup_and_quarantine(tmp_path: Path):
    quarantine = tmp_path / "csv_quarantine.jsonl"
    adapter = CsvAdapter(FIXTURES / "sample_findings.csv")
    report = IngestionPipeline(adapter, quarantine_path=quarantine).run()

    assert report.raw_count == 4
    assert report.valid_count == 3
    assert report.rejected_count == 1
    assert report.deduplicated_count == 2  # CSV-001 & CSV-002 deduplicated
    assert quarantine.exists()

    quarantined_lines = [json.loads(line) for line in quarantine.read_text().splitlines()]
    assert len(quarantined_lines) == 1
    assert quarantined_lines[0]["raw_record"]["finding_id"] == "CSV-BAD"

    # Verify KPI calculation from ingested CSV events
    df = events_to_findings_df(report.events)
    risks = pd.read_csv(ROOT / "data/risks.csv")
    phishing = pd.read_csv(ROOT / "data/phishing.csv", parse_dates=["campaign_date"])
    patching = pd.read_csv(ROOT / "data/patching.csv", parse_dates=["patch_released", "patch_applied"])
    metrics = analytics.compute_dashboard_metrics(
        risks, df, phishing, patching, as_of_date=date(2026, 9, 15)
    )
    assert metrics["sla_now"] == 100.0
    assert metrics["mttr_high_now"] == 10.0
    assert metrics["aging"]["Critical"][0] == 1  # CSV-003 open 14 days


def test_json_adapter_ndjson_and_array(tmp_path: Path):
    # NDJSON with duplicate + malformed JSON + invalid IP
    quarantine = tmp_path / "json_quarantine.jsonl"
    adapter = JsonAdapter(FIXTURES / "sample_events.ndjson")
    report = IngestionPipeline(adapter, quarantine_path=quarantine).run()

    assert report.raw_count == 5
    assert report.valid_count == 3
    assert report.rejected_count == 2
    assert report.deduplicated_count == 2  # JSON-1 & JSON-2 merged
    assert quarantine.exists()
    assert len(quarantine.read_text().splitlines()) == 2

    merged = next(e for e in report.events if e.event_id == "JSON-1")
    assert merged.occurrence_count == 2
    assert merged.risk_score == 95.0

    # JSON array format
    arr_file = tmp_path / "events.json"
    arr_file.write_text(
        json.dumps(
            [
                {
                    "event_id": "ARR-1",
                    "source": "Sentinel",
                    "event_type": "Phishing",
                    "severity": "Medium",
                    "timestamp": "2026-09-01T10:00:00Z",
                    "asset": "Email platform",
                    "description": "Suspicious link clicked",
                    "risk_score": 50,
                }
            ]
        ),
        encoding="utf-8",
    )
    arr_report = IngestionPipeline(get_adapter("json", arr_file)).run()
    assert arr_report.valid_count == 1
    assert arr_report.rejected_count == 0


def test_syslog_adapter_rfc5424_cef_leef_and_quarantine(tmp_path: Path):
    quarantine = tmp_path / "syslog_quarantine.jsonl"
    adapter = SyslogAdapter(FIXTURES / "sample_syslog.log")
    report = IngestionPipeline(adapter, quarantine_path=quarantine).run()

    assert report.raw_count == 4
    assert report.valid_count == 3
    assert report.rejected_count == 1
    assert report.deduplicated_count == 3
    assert quarantine.exists()

    by_id = {ev.event_id: ev for ev in report.events}
    # RFC 5424 (<131> -> 131 % 8 = 3 -> High)
    assert by_id["AUTH-101"].severity == "High"
    assert by_id["AUTH-101"].source_ip == "203.0.113.19"
    assert by_id["AUTH-101"].asset == "vpn-gw-01.corp.local"
    # CEF (severity 9 -> Critical)
    assert by_id["THREAT-900"].severity == "Critical"
    assert by_id["THREAT-900"].source == "PaloAlto PAN-OS"
    assert by_id["THREAT-900"].asset == "Customer web portal"
    # LEEF (sev 8 -> High)
    assert by_id["OFFENSE-55"].severity == "High"
    assert by_id["OFFENSE-55"].source == "IBM QRadar"
    assert by_id["OFFENSE-55"].asset == "Active Directory"


def test_run_py_cli_ingest_end_to_end(tmp_path: Path):
    quarantine = tmp_path / "cli_quarantine.jsonl"
    res = subprocess.run(
        [
            sys.executable,
            "run.py",
            "--ingest",
            str(FIXTURES / "sample_events.ndjson"),
            "--format",
            "json",
            "--quarantine",
            str(quarantine),
            "--build-only",
            "--skip-data",
            "--skip-tests",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Ingested JSON Security Events: raw=5 valid=3 deduped=2 rejected=2" in res.stdout
    assert "Build and verification complete." in res.stdout
    assert quarantine.exists()
    assert (ROOT / "dist/dashboard.html").exists()

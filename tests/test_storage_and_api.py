from pathlib import Path
import subprocess
import sys

from fastapi.testclient import TestClient

import analytics
from api import create_app
from normalization import CanonicalSecurityEvent
from storage import RiskRepository

ROOT = Path(__file__).parent.parent


def test_sqlite_repository_idempotent_upsert_and_csv_seed(tmp_path: Path):
    db_path = tmp_path / "test_rskd.db"
    repo = RiskRepository(db_path)

    ev1 = CanonicalSecurityEvent(
        event_id="EVT-100",
        source="Splunk",
        event_type="Brute Force",
        severity="Medium",
        source_ip="192.168.1.5",
        timestamp="2026-09-01T08:00:00Z",
        asset="VPN gateway",
        description="Failed logins",
        risk_score=50.0,
    )
    ev2 = CanonicalSecurityEvent(
        event_id="EVT-101",
        source="splunk",
        event_type="brute force",
        severity="High",
        timestamp="2026-09-01T14:00:00Z",
        asset="VPN gateway",
        description="Failed logins",
        risk_score=75.0,
        status="Closed",
        closed="2026-09-02T10:00:00Z",
        owner="CISO",
    )

    repo.upsert_events([ev1])
    repo.upsert_events([ev2])

    stored = repo.list_events()
    assert len(stored) == 1
    assert stored[0].occurrence_count == 2
    assert stored[0].severity == "High"
    assert stored[0].risk_score == 75.0
    assert stored[0].status == "Closed"
    assert stored[0].owner == "CISO"

    # Seed from existing data/*.csv into a fresh DB and verify analytics compatibility
    seeded_repo = RiskRepository(tmp_path / "seeded.db")
    counts = seeded_repo.seed_from_csv_dir(ROOT / "data")
    assert counts["risks"] == 60
    assert counts["phishing"] == 12
    assert counts["events"] > 0

    dfs = seeded_repo.load_dataframes()
    m = analytics.compute_dashboard_metrics(
        dfs["risks"], dfs["findings"], dfs["phishing"], dfs["patching"]
    )
    assert m["n_risks"] == 60
    assert 0 <= m["sla_now"] <= 100


def test_fastapi_endpoints_end_to_end(tmp_path: Path):
    db_path = tmp_path / "api_rskd.db"
    export_dir = tmp_path / "export"
    app = create_app(db_path=db_path, export_dir=export_dir)
    client = TestClient(app)

    # 1. Health check
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # 2. Risk CRUD + validation
    bad_risk = client.post(
        "/api/risks",
        json={
            "id": "R-BAD",
            "asset": "DB",
            "threat": "Leak",
            "iso_ref": "A.8.9",
            "likelihood": 6,  # invalid > 5
            "impact": 4,
            "owner": "CISO",
            "residual_likelihood": 3,
            "residual_impact": 4,
        },
    )
    assert bad_risk.status_code == 422

    created = client.post(
        "/api/risks",
        json={
            "id": "R-API-001",
            "asset": "Customer database",
            "threat": "SQL injection",
            "vulnerability": "Unparameterized query",
            "iso_ref": "A.8.28",
            "likelihood": 5,
            "impact": 5,
            "owner": "Engineering Lead",
            "treatment": "Mitigate",
            "controls": "WAF + SAST",
            "residual_likelihood": 4,
            "residual_impact": 4,
            "status": "Open",
            "next_review": "2027-01-15",
        },
    )
    assert created.status_code == 201
    created_data = created.json()
    assert created_data["inherent_score"] == 25
    assert created_data["residual_score"] == 16
    assert created_data["residual_band"] == "High"

    high_risks = client.get("/api/risks?band=High")
    assert high_risks.status_code == 200
    assert len(high_risks.json()) == 1
    assert high_risks.json()[0]["id"] == "R-API-001"

    # 3. Ingest SIEM records via POST /api/ingest/splunk
    ingest_payload = {
        "records": [
            {
                "notable_id": "SPL-API-1",
                "rule_name": "Brute Force",
                "rule_description": "Repeated failed logins",
                "risk_score": 85,
                "src_ip": "192.168.10.2",
                "_time": "2026-09-01T10:00:00Z",
                "host": "VPN gateway",
                "closed": "2026-09-03T10:00:00Z",
                "owner": "CISO",
            },
            {
                "notable_id": "SPL-API-2",
                "rule_name": "Anomalous Login",
                "rule_description": "Impossible travel",
                "risk_score": 70,
                "src_ip": "198.51.100.8",
                "_time": "2026-09-05T10:00:00Z",
                "host": "Active Directory",
                "owner": "Head of IT",
            },
        ]
    }
    ing = client.post("/api/ingest/splunk", json=ingest_payload)
    assert ing.status_code == 200
    ing_data = ing.json()
    assert ing_data["valid_count"] == 2
    assert ing_data["rejected_count"] == 0
    assert ing_data["run_id"] >= 1

    # Re-ingest same payload -> idempotent count in DB stays 2
    client.post("/api/ingest/splunk", json=ingest_payload)
    assert len(app.state.repo.list_events()) == 2

    # Unsupported source -> 400
    assert client.post("/api/ingest/unknown_siem", json={"records": [{}]}).status_code == 400

    # 4. Deterministic KPIs from DB
    kpis_resp = client.get("/api/kpis")
    assert kpis_resp.status_code == 200
    kpi_data = kpis_resp.json()
    assert kpi_data["n_risks"] == 1
    assert kpi_data["high_risks"] == 1
    assert kpi_data["n_findings"] == 2
    assert kpi_data["sla_now"] == 100.0
    assert kpi_data["tile_statuses"]["sla_pct"] == "good"

    # 5. Export static dashboard HTML from current DB state
    exp = client.post("/api/export/static")
    assert exp.status_code == 200
    out_file = export_dir / "dashboard.html"
    assert out_file.exists() and out_file.stat().st_size > 100_000
    html = out_file.read_text(encoding="utf-8")
    assert "R-API-001" in html
    assert "Customer database" in html


def test_run_py_db_mode_builds_static_pages(tmp_path: Path):
    db_path = tmp_path / "cli_rskd.db"
    res = subprocess.run(
        [sys.executable, "run.py", "--db", str(db_path), "--build-only", "--skip-tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Initializing SQLite DB" in res.stdout
    assert "Build and verification complete." in res.stdout
    assert db_path.exists()
    assert (ROOT / "dist/dashboard.html").exists()

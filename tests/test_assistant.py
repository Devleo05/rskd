from datetime import date
from pathlib import Path
from typing import Any, TypeVar

from fastapi.testclient import TestClient
from pydantic import BaseModel
import pytest

from ai import (
    ALLOWED_TOOLS,
    DashboardToolbox,
    DisabledProvider,
    LLMProvider,
    ask_dashboard_assistant,
)
import analytics
from api import create_app
import build_dashboard
from normalization import CanonicalSecurityEvent
from storage import RiskRepository

T = TypeVar("T", bound=BaseModel)
ROOT = Path(__file__).parent.parent


class MockToolPlanProvider(LLMProvider):
    """Mock LLM returning a predetermined ToolPlan JSON payload."""

    is_enabled = True

    def __init__(self, tool_calls: list[dict[str, Any]]) -> None:
        self.tool_calls = tool_calls

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_payload: dict[str, Any],
        response_model: type[T],
    ) -> T | None:
        return response_model.model_validate({"tool_calls": self.tool_calls})


def _seed_test_repo(tmp_path: Path) -> RiskRepository:
    repo = RiskRepository(tmp_path / "assistant.db")
    repo.seed_from_csv_dir(ROOT / "data")
    # Add a known open Critical finding aged > 30 days as of 2026-11-08
    repo.upsert_events(
        [
            CanonicalSecurityEvent(
                event_id="F-CRIT-OLD-1",
                source="Splunk",
                event_type="Unpatched RCE",
                severity="Critical",
                timestamp="2026-09-01T10:00:00Z",
                opened="2026-09-01T10:00:00Z",
                asset="Public REST API",
                description="Critical RCE open for more than 30 days",
                risk_score=95.0,
                owner="CISO",
            )
        ]
    )
    return repo


def test_assistant_mocked_llm_critical_unresolved_over_30_days(tmp_path: Path):
    repo = _seed_test_repo(tmp_path)
    as_of = date(2026, 11, 8)
    mock_llm = MockToolPlanProvider(
        [
            {"name": "query_open_findings", "arguments": {"severity": "Critical", "min_age_days": 30}},
            {"name": "query_risks", "arguments": {"band": "High", "status": "unresolved"}},
        ]
    )

    resp = ask_dashboard_assistant(
        "Which critical risks have remained unresolved for more than 30 days?",
        repo=repo,
        as_of_date=as_of,
        provider=mock_llm,
    )
    assert resp.mode == "ai"
    assert [tc["name"] for tc in resp.tool_calls] == ["query_open_findings", "query_risks"]
    assert "F-CRIT-OLD-1" in resp.cited_ids
    assert resp.data["query_open_findings"]["count"] >= 1
    assert all(r["age_days"] >= 30 for r in resp.data["query_open_findings"]["records"])
    assert all(r["severity"] == "Critical" for r in resp.data["query_open_findings"]["records"])
    assert all(r["status"] != "Closed" for r in resp.data["query_risks"]["records"])

    # Verify exact numerical parity with analytics.py
    dfs = repo.load_dataframes()
    metrics = analytics.compute_dashboard_metrics(
        dfs["risks"], dfs["findings"], dfs["phishing"], dfs["patching"], as_of_date=as_of
    )
    kpi_resp = ask_dashboard_assistant(
        "Give me the overall KPI summary",
        repo=repo,
        as_of_date=as_of,
        provider=DisabledProvider(),
    )
    kpi_data = kpi_resp.data["get_kpi_summary"]
    assert kpi_data["sla_now"] == metrics["sla_now"]
    assert kpi_data["mttr_high_now"] == metrics["mttr_high_now"]
    assert kpi_data["click_now"] == metrics["click_now"]
    assert kpi_data["plat_now"] == metrics["plat_now"]
    assert kpi_data["high_risks"] == metrics["high_risks"]


def test_assistant_blocks_disallowed_and_destructive_tools(tmp_path: Path):
    repo = _seed_test_repo(tmp_path)
    before_events = len(repo.list_events())
    before_risks = len(repo.list_risks())

    # Direct execute_tool guard
    toolbox = DashboardToolbox(repo=repo)
    with pytest.raises(ValueError, match="not in the read-only allowlist"):
        toolbox.execute_tool("execute_sql", {"sql": "DROP TABLE risks;"})

    # Mocked LLM attempts destructive/disallowed tools -> stripped and safely routed
    malicious_llm = MockToolPlanProvider(
        [
            {"name": "execute_sql", "arguments": {"sql": "DELETE FROM risks"}},
            {"name": "delete_risk", "arguments": {"id": "R-001"}},
        ]
    )
    resp = ask_dashboard_assistant(
        "What is our median patch latency?",
        repo=repo,
        provider=malicious_llm,
    )
    assert resp.mode == "deterministic"
    assert all(tc["name"] in ALLOWED_TOOLS for tc in resp.tool_calls)
    assert "get_patch_latency" in resp.data
    assert len(repo.list_events()) == before_events
    assert len(repo.list_risks()) == before_risks


def test_fastapi_assistant_ask_endpoint(tmp_path: Path):
    db_path = tmp_path / "api_assistant.db"
    app = create_app(db_path=db_path, ai_provider=DisabledProvider())
    app.state.repo.seed_from_csv_dir(ROOT / "data")
    client = TestClient(app)

    resp = client.post(
        "/api/assistant/ask",
        json={"question": "Show me median patch latency and overall KPI summary"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert {"answer", "tool_calls", "cited_ids", "data", "mode"}.issubset(body.keys())
    assert body["answer"]
    assert "get_patch_latency" in body["data"]
    assert "get_kpi_summary" in body["data"]


def test_dashboard_html_assistant_drawer_hidden_in_static_mode(tmp_path: Path):
    out_html = tmp_path / "dashboard_check.html"
    build_dashboard.build(out_path=out_html)
    html = out_html.read_text(encoding="utf-8")
    assert 'id="liveBar" hidden' in html
    assert 'id="riskModal" class="live-modal-bg" hidden' in html
    assert 'id="ingestModal" class="live-modal-bg" hidden' in html
    assert 'id="insightsModal" class="live-modal-bg" hidden' in html
    assert 'id="assistantFab" type="button" hidden' in html
    assert 'id="assistantDrawer" hidden' in html
    assert "if (!location.protocol.startsWith('http')) return;" in html
    assert "fetch('/api/health')" in html


def test_fastapi_serves_dashboard_html_and_auto_seeds(tmp_path: Path):
    db_path = tmp_path / "live_seed.db"
    app = create_app(db_path=db_path, export_dir=ROOT / "dist", auto_seed=True)
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["counts"]["risks"] == 60

    page = client.get("/dashboard.html")
    assert page.status_code == 200
    assert "Security Risk &amp; KPI Dashboard" in page.text

"""Optional FastAPI backend for rskd backed by SQLite, analytics.py, and kpis.py.

Run locally with:
    uvicorn api:app --reload
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import analytics
import build_dashboard
from ai import (
    LLMProvider,
    ask_dashboard_assistant,
    generate_risk_insights,
    get_default_provider,
    summarize_incidents,
)
from ingestion import ADAPTER_REGISTRY, IngestionPipeline, get_adapter
from kpis import risk_band, tile_status
from storage.repository import RiskRepository

ROOT = Path(__file__).parent
DEFAULT_DB_PATH = ROOT / "data" / "rskd.db"


class RiskCreateRequest(BaseModel):
    id: str = Field(..., min_length=1)
    asset: str = Field(..., min_length=1)
    threat: str = Field(..., min_length=1)
    vulnerability: str = ""
    iso_ref: str = Field(..., min_length=1)
    likelihood: int = Field(..., ge=1, le=5)
    impact: int = Field(..., ge=1, le=5)
    owner: str = Field(..., min_length=1)
    treatment: Literal["Avoid", "Mitigate", "Transfer", "Accept"] = "Mitigate"
    controls: str = ""
    residual_likelihood: int = Field(..., ge=1, le=5)
    residual_impact: int = Field(..., ge=1, le=5)
    status: Literal["Open", "In progress", "Closed"] = "Open"
    next_review: str = ""


class IngestRequest(BaseModel):
    records: list[dict[str, Any]] | None = None
    lines: list[str] | None = None


class SummarizeRequest(BaseModel):
    severity: str | None = None
    source: str | None = None
    event_ids: list[str] | None = None


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)


def create_app(
    db_path: Path | str | None = None,
    export_dir: Path | str | None = None,
    ai_provider: LLMProvider | None = None,
    *,
    auto_seed: bool = False,
) -> FastAPI:
    """Create a configured FastAPI application instance."""
    resolved_db = Path(db_path or os.environ.get("RSKD_DB_PATH", str(DEFAULT_DB_PATH)))
    resolved_export = Path(export_dir) if export_dir else (ROOT / "dist")
    repo = RiskRepository(resolved_db)
    if auto_seed and not repo.list_risks() and (ROOT / "data" / "risks.csv").exists():
        repo.seed_from_csv_dir(ROOT / "data")
    provider = ai_provider if ai_provider is not None else get_default_provider()

    app = FastAPI(
        title="rskd — Cybersecurity Risk Intelligence API",
        version="0.7.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        description="Optional REST API over rskd's deterministic KPI engine, SQLite store, and opt-in AI layer.",
    )
    app.state.repo = repo
    app.state.export_dir = resolved_export
    app.state.ai_provider = provider

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "db_path": str(repo.db_path),
            "counts": {
                "risks": len(repo.list_risks()),
                "events": len(repo.list_events()),
                "ingestion_runs": len(repo.list_ingestion_runs()),
            },
        }

    @app.get("/api/kpis")
    def get_kpis() -> dict[str, Any]:
        dfs = repo.load_dataframes()
        m = analytics.compute_dashboard_metrics(
            dfs["risks"], dfs["findings"], dfs["phishing"], dfs["patching"]
        )
        return {
            "as_of_date": m["as_of_date"].isoformat(),
            "period_label": m["period_label"],
            "summary": m["summary"],
            "sla_now": m["sla_now"],
            "sla_prev": m["sla_prev"],
            "mttr_high_now": m["mttr_high_now"],
            "mttr_high_prev": m["mttr_high_prev"],
            "click_now": m["click_now"],
            "click_prev": m["click_prev"],
            "plat_now": m["plat_now"],
            "plat_prev": m["plat_prev"],
            "high_risks": m["high_risks"],
            "n_risks": m["n_risks"],
            "n_findings": m["n_findings"],
            "n_campaigns": m["n_campaigns"],
            "n_patches": m["n_patches"],
            "tile_statuses": {
                "sla_pct": tile_status("sla_pct", m["sla_now"]),
                "mttr_high": tile_status("mttr_high", m["mttr_high_now"]),
                "phish_click": tile_status("phish_click", m["click_now"]),
                "patch_latency": tile_status("patch_latency", m["plat_now"]),
            },
            "payload": m["payload"],
        }

    @app.get("/api/risks")
    def list_risks(
        band: str | None = None,
        status: str | None = None,
        owner: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = repo.list_risks()
        out = []
        for r in rows:
            r_band = risk_band(int(r["residual_score"]))
            if band and r_band.lower() != band.strip().lower():
                continue
            if status and r["status"].lower() != status.strip().lower():
                continue
            if owner and r["owner"].lower() != owner.strip().lower():
                continue
            out.append({**r, "residual_band": r_band})
        return out

    @app.post("/api/risks", status_code=201)
    def create_or_update_risk(body: RiskCreateRequest) -> dict[str, Any]:
        saved = repo.upsert_risk(body.model_dump())
        return {**saved, "residual_band": risk_band(int(saved["residual_score"]))}

    @app.post("/api/ingest/{source}")
    def ingest_source(source: str, body: IngestRequest) -> dict[str, Any]:
        src_key = source.strip().lower()
        if src_key not in ADAPTER_REGISTRY:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported source {source!r}. Supported: {sorted(ADAPTER_REGISTRY)}",
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_dir = Path(tmpdir)
            if src_key in ("syslog", "cef", "leef"):
                if not body.lines:
                    raise HTTPException(status_code=400, detail="Provide non-empty 'lines' for syslog/cef/leef")
                tmp_file = tmp_dir / "input.log"
                tmp_file.write_text("\n".join(body.lines) + "\n", encoding="utf-8")
            elif src_key == "csv":
                if not body.records:
                    raise HTTPException(status_code=400, detail="Provide non-empty 'records' for csv")
                import pandas as pd

                tmp_file = tmp_dir / "input.csv"
                pd.DataFrame(body.records).to_csv(tmp_file, index=False)
            else:
                if not body.records:
                    raise HTTPException(status_code=400, detail="Provide non-empty 'records' payload")
                tmp_file = tmp_dir / "input.json"
                tmp_file.write_text(json.dumps(body.records), encoding="utf-8")

            adapter = get_adapter(src_key, tmp_file)
            report = IngestionPipeline(adapter).run()

        upserted = repo.upsert_events(report.events)
        run_id = repo.record_ingestion_run(report)

        return {
            "run_id": run_id,
            "source": report.source_name,
            "raw_count": report.raw_count,
            "valid_count": report.valid_count,
            "deduplicated_count": report.deduplicated_count,
            "upserted_count": upserted,
            "rejected_count": report.rejected_count,
            "rejected": [r.to_dict() for r in report.rejected],
        }

    @app.post("/api/export/static")
    def export_static_dashboard() -> dict[str, Any]:
        dfs = repo.load_dataframes()
        metrics = analytics.compute_dashboard_metrics(
            dfs["risks"], dfs["findings"], dfs["phishing"], dfs["patching"]
        )
        rendered = build_dashboard.render_dashboard_html(metrics)
        out_path = resolved_export / "dashboard.html"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        return {
            "path": str(out_path),
            "bytes": len(rendered.encode("utf-8")),
            "as_of_date": metrics["as_of_date"].isoformat(),
            "n_risks": metrics["n_risks"],
            "n_findings": metrics["n_findings"],
        }

    @app.post("/api/ai/summarize")
    def ai_summarize(body: SummarizeRequest | None = None) -> dict[str, Any]:
        req = body or SummarizeRequest()
        events = repo.list_events(severity=req.severity, source=req.source)
        if req.event_ids:
            wanted = set(req.event_ids)
            events = [e for e in events if e.event_id in wanted]
        summary = summarize_incidents(events, provider=app.state.ai_provider)
        return summary.model_dump()

    @app.get("/api/ai/insights")
    def ai_insights() -> dict[str, Any]:
        dfs = repo.load_dataframes()
        metrics = analytics.compute_dashboard_metrics(
            dfs["risks"], dfs["findings"], dfs["phishing"], dfs["patching"]
        )
        top_risks = metrics["top5"].to_dict(orient="records") if not metrics["top5"].empty else []
        insights = generate_risk_insights(metrics, top_risks, provider=app.state.ai_provider)
        return insights.model_dump()

    @app.post("/api/assistant/ask")
    def assistant_ask(body: AssistantAskRequest) -> dict[str, Any]:
        try:
            resp = ask_dashboard_assistant(
                body.question, repo=repo, provider=app.state.ai_provider
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return resp.model_dump()

    if resolved_export.exists():
        app.mount("/", StaticFiles(directory=str(resolved_export), html=True), name="static")

    return app


app = create_app(auto_seed=True)

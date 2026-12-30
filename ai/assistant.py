"""Read-only Natural-Language Dashboard Assistant backed by typed deterministic tools.

Never allows arbitrary SQL execution or LLM-invented KPI numbers: every question is
routed to an allowlist of read-only query functions over SQLite/DataFrames and analytics.py.
"""
from __future__ import annotations

from datetime import date
import re
from typing import Any, Literal, Mapping

import pandas as pd
from pydantic import BaseModel, Field

import analytics
from ai.provider import LLMProvider, get_default_provider, sanitize_untrusted_text
from kpis import TARGETS, age_bucket, risk_band, tile_status
from storage.repository import RiskRepository

ALLOWED_TOOLS: frozenset[str] = frozenset(
    {
        "query_open_findings",
        "query_risks",
        "get_kpi_summary",
        "get_patch_latency",
    }
)


class _RawToolCall(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class _ToolPlan(BaseModel):
    tool_calls: list[_RawToolCall] = Field(default_factory=list)


class AssistantResponse(BaseModel):
    """Structured response returned by the Natural-Language Dashboard Assistant."""

    answer: str
    tool_calls: list[dict[str, Any]]
    cited_ids: list[str]
    data: dict[str, Any]
    mode: Literal["ai", "deterministic"] = "deterministic"


class DashboardToolbox:
    """Strict allowlist of read-only query tools over repository DataFrames and analytics.py."""

    def __init__(
        self,
        *,
        repo: RiskRepository | None = None,
        dataframes: Mapping[str, pd.DataFrame] | None = None,
        as_of_date: date | None = None,
    ) -> None:
        if repo is None and dataframes is None:
            raise ValueError("Provide either repo or dataframes to DashboardToolbox")
        self._repo = repo
        self._dataframes = dict(dataframes) if dataframes is not None else None
        self._as_of_date = as_of_date

    def _dfs(self) -> dict[str, pd.DataFrame]:
        if self._dataframes is not None:
            return self._dataframes
        assert self._repo is not None
        return self._repo.load_dataframes()

    def query_open_findings(
        self,
        severity: str | None = None,
        min_age_days: int | None = None,
        source: str | None = None,
        owner: str | None = None,
    ) -> dict[str, Any]:
        """Return currently open (unresolved) findings matching optional filters."""
        dfs = self._dfs()
        findings = dfs["findings"].copy()
        as_of = self._as_of_date or analytics.infer_as_of_date(
            findings, dfs["phishing"], dfs["patching"]
        )
        if findings.empty:
            return {"count": 0, "as_of_date": as_of.isoformat(), "records": []}

        for col in ("opened", "due", "closed"):
            findings[col] = pd.to_datetime(findings[col], errors="coerce")

        open_df = findings[findings["closed"].isna()].copy()
        open_df["age_days"] = (pd.Timestamp(as_of) - open_df["opened"]).dt.days.fillna(0).clip(lower=0).astype(int)

        if severity:
            open_df = open_df[open_df["severity"].astype(str).str.lower() == severity.strip().lower()]
        if min_age_days is not None:
            open_df = open_df[open_df["age_days"] >= int(min_age_days)]
        if source:
            open_df = open_df[open_df["source"].astype(str).str.lower().str.contains(source.strip().lower(), regex=False)]
        if owner:
            open_df = open_df[open_df["owner"].astype(str).str.lower().str.contains(owner.strip().lower(), regex=False)]

        open_df = open_df.sort_values(["age_days", "id"], ascending=[False, True])
        records = [
            {
                "id": str(r["id"]),
                "source": str(r["source"]),
                "severity": str(r["severity"]),
                "opened": r["opened"].date().isoformat() if pd.notna(r["opened"]) else None,
                "due": r["due"].date().isoformat() if pd.notna(r["due"]) else None,
                "age_days": int(r["age_days"]),
                "age_bucket": age_bucket(int(r["age_days"])),
                "owner": str(r["owner"]),
            }
            for _, r in open_df.iterrows()
        ]
        return {"count": len(records), "as_of_date": as_of.isoformat(), "records": records}

    def query_risks(
        self,
        band: str | None = None,
        status: str | None = None,
        asset: str | None = None,
        iso_ref: str | None = None,
    ) -> dict[str, Any]:
        """Return risk register entries matching optional band/status/asset/ISO filters."""
        risks = self._dfs()["risks"].copy()
        if risks.empty:
            return {"count": 0, "records": []}

        # Normalize band aliases ("critical" -> "High" on the 5x5 matrix)
        target_band = None
        if band:
            b = band.strip().lower()
            target_band = "high" if b == "critical" else b

        records: list[dict[str, Any]] = []
        for _, r in risks.sort_values("residual_score", ascending=False).iterrows():
            score = int(r["residual_score"])
            r_band = risk_band(score)
            r_status = str(r["status"])
            r_asset = str(r["asset"])
            r_iso = str(r["iso_ref"])

            if target_band and r_band.lower() != target_band:
                continue
            if status:
                st = status.strip().lower()
                if st in ("unresolved", "not closed", "active"):
                    if r_status.lower() == "closed":
                        continue
                elif r_status.lower() != st:
                    continue
            if asset and asset.strip().lower() not in r_asset.lower():
                continue
            if iso_ref and not r_iso.lower().startswith(iso_ref.strip().lower()):
                continue

            records.append(
                {
                    "id": str(r["id"]),
                    "asset": r_asset,
                    "threat": str(r["threat"]),
                    "iso_ref": r_iso,
                    "residual_score": score,
                    "residual_band": r_band,
                    "treatment": str(r["treatment"]),
                    "owner": str(r["owner"]),
                    "status": r_status,
                }
            )
        return {"count": len(records), "records": records}

    def get_kpi_summary(self) -> dict[str, Any]:
        """Return exact deterministic KPI snapshot from analytics.py and kpis.py."""
        dfs = self._dfs()
        m = analytics.compute_dashboard_metrics(
            dfs["risks"], dfs["findings"], dfs["phishing"], dfs["patching"], as_of_date=self._as_of_date
        )
        return {
            "as_of_date": m["as_of_date"].isoformat(),
            "period_label": m["period_label"],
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
            "tile_statuses": {
                "sla_pct": tile_status("sla_pct", m["sla_now"]),
                "mttr_high": tile_status("mttr_high", m["mttr_high_now"]),
                "phish_click": tile_status("phish_click", m["click_now"]),
                "patch_latency": tile_status("patch_latency", m["plat_now"]),
            },
            "summary": m["summary"],
        }

    def get_patch_latency(self, asset_class: str | None = None) -> dict[str, Any]:
        """Return last-quarter median patch latency overall and per asset class."""
        dfs = self._dfs()
        m = analytics.compute_dashboard_metrics(
            dfs["risks"], dfs["findings"], dfs["phishing"], dfs["patching"], as_of_date=self._as_of_date
        )
        labels = m["payload"]["patch"]["labels"]
        values = m["payload"]["patch"]["values"]
        by_class = [
            {"asset_class": lbl, "median_days": val}
            for lbl, val in zip(labels, values)
            if not asset_class or asset_class.strip().lower() in lbl.lower()
        ]
        return {
            "overall_median_days": m["plat_now"],
            "target_days": TARGETS["patch_latency"]["target"],
            "status": tile_status("patch_latency", m["plat_now"]),
            "by_asset_class": by_class,
        }

    def execute_tool(self, name: str, arguments: Mapping[str, Any]) -> dict[str, Any]:
        """Execute an allowlisted read-only tool with filtered keyword arguments."""
        if name not in ALLOWED_TOOLS:
            raise ValueError(f"Tool {name!r} is not in the read-only allowlist")
        if name == "query_open_findings":
            return self.query_open_findings(
                severity=arguments.get("severity"),
                min_age_days=arguments.get("min_age_days"),
                source=arguments.get("source"),
                owner=arguments.get("owner"),
            )
        if name == "query_risks":
            return self.query_risks(
                band=arguments.get("band"),
                status=arguments.get("status"),
                asset=arguments.get("asset"),
                iso_ref=arguments.get("iso_ref"),
            )
        if name == "get_kpi_summary":
            return self.get_kpi_summary()
        if name == "get_patch_latency":
            return self.get_patch_latency(asset_class=arguments.get("asset_class"))
        raise ValueError(f"Unhandled tool: {name!r}")


_DAYS_RE = re.compile(r"(?:more\s+than|over|older\s+than|>=?)\s*(\d+)\s*days?", re.IGNORECASE)
_ISO_RE = re.compile(r"\b(A\.\d+(?:\.\d+)?)\b", re.IGNORECASE)


def _deterministic_route(question: str) -> list[_RawToolCall]:
    """Fallback deterministic intent router when no LLM provider is enabled."""
    q = question.lower()
    calls: list[_RawToolCall] = []

    days_match = _DAYS_RE.search(question)
    min_age = int(days_match.group(1)) if days_match else None
    iso_match = _ISO_RE.search(question)
    iso_ref = iso_match.group(1).upper() if iso_match else None

    sev = None
    for candidate in ("critical", "high", "medium", "low"):
        if re.search(rf"\b{candidate}\b", q):
            sev = candidate.capitalize()
            break

    if any(w in q for w in ("patch", "latency", "patching")):
        calls.append(_RawToolCall(name="get_patch_latency", arguments={}))

    if any(w in q for w in ("finding", "unresolved", "open", "overdue", "aging")) or min_age is not None:
        calls.append(
            _RawToolCall(
                name="query_open_findings",
                arguments={"severity": sev, "min_age_days": min_age},
            )
        )

    if any(w in q for w in ("risk", "iso", "heatmap", "register")) or iso_ref:
        status = "unresolved" if any(w in q for w in ("unresolved", "open", "active")) else None
        calls.append(
            _RawToolCall(
                name="query_risks",
                arguments={"band": sev, "status": status, "iso_ref": iso_ref},
            )
        )

    if not calls or any(w in q for w in ("kpi", "sla", "mttr", "phishing", "summary", "posture", "overall")):
        calls.append(_RawToolCall(name="get_kpi_summary", arguments={}))

    return calls


def _format_answer(executed: list[tuple[str, dict[str, Any], dict[str, Any]]]) -> tuple[str, list[str]]:
    """Format a concise, grounded answer and extract all cited record IDs."""
    parts: list[str] = []
    cited_ids: list[str] = []

    for name, args, res in executed:
        if name == "query_open_findings":
            recs = res.get("records", [])
            ids = [r["id"] for r in recs[:10]]
            cited_ids.extend(ids)
            qual = []
            if args.get("severity"):
                qual.append(str(args["severity"]))
            if args.get("min_age_days") is not None:
                qual.append(f"aged ≥{args['min_age_days']}d")
            label = " ".join(qual) + " " if qual else ""
            if recs:
                id_preview = ", ".join(f"{r['id']} ({r['age_days']}d)" for r in recs[:5])
                extra = f" (+{len(recs) - 5} more)" if len(recs) > 5 else ""
                parts.append(
                    f"Found {res['count']} open {label}finding(s) as of {res['as_of_date']}: {id_preview}{extra}."
                )
            else:
                parts.append(f"No open {label}findings matched as of {res['as_of_date']}.")

        elif name == "query_risks":
            recs = res.get("records", [])
            ids = [r["id"] for r in recs[:10]]
            cited_ids.extend(ids)
            if recs:
                preview = ", ".join(f"{r['id']} ({r['asset']}, score {r['residual_score']})" for r in recs[:5])
                extra = f" (+{len(recs) - 5} more)" if len(recs) > 5 else ""
                parts.append(f"Found {res['count']} matching risk(s): {preview}{extra}.")
            else:
                parts.append("No risk register entries matched those filters.")

        elif name == "get_kpi_summary":
            parts.append(
                f"KPI snapshot ({res['as_of_date']}): SLA {res['sla_now']}% ({res['tile_statuses']['sla_pct']}), "
                f"High MTTR {res['mttr_high_now']}d, Phishing click {res['click_now']}%, "
                f"Patch latency {res['plat_now']}d, High-band risks: {res['high_risks']}/{res['n_risks']}."
            )

        elif name == "get_patch_latency":
            by_cls = ", ".join(f"{c['asset_class']}: {c['median_days']}d" for c in res.get("by_asset_class", []))
            parts.append(
                f"Median patch latency is {res['overall_median_days']}d (target ≤ {res['target_days']}d)"
                + (f" — by asset class: {by_cls}." if by_cls else ".")
            )

    deduped_ids = list(dict.fromkeys(cited_ids))
    return " ".join(parts), deduped_ids


def ask_dashboard_assistant(
    question: str,
    *,
    repo: RiskRepository | None = None,
    dataframes: Mapping[str, pd.DataFrame] | None = None,
    as_of_date: date | None = None,
    provider: LLMProvider | None = None,
) -> AssistantResponse:
    """Translate a natural-language question into allowlisted read-only tool calls."""
    clean_q = sanitize_untrusted_text(question, max_len=400)
    if not clean_q:
        raise ValueError("Question cannot be empty")

    toolbox = DashboardToolbox(repo=repo, dataframes=dataframes, as_of_date=as_of_date)
    active_provider = provider if provider is not None else get_default_provider()

    planned_calls: list[_RawToolCall] = []
    mode: Literal["ai", "deterministic"] = "deterministic"

    if active_provider.is_enabled:
        system_prompt = (
            "You are a read-only security dashboard query planner. Translate the user's question "
            "into one or more tool_calls using ONLY these allowlisted tools:\n"
            "1. query_open_findings(severity?, min_age_days?, source?, owner?)\n"
            "2. query_risks(band?, status?, asset?, iso_ref?)\n"
            "3. get_kpi_summary()\n"
            "4. get_patch_latency(asset_class?)\n"
            "NEVER invent other tool names or SQL queries."
        )
        plan = active_provider.generate_structured(
            system_prompt=system_prompt,
            user_payload={"question": clean_q},
            response_model=_ToolPlan,
        )
        if plan is not None:
            # Filter strictly to allowlisted tools
            valid_calls = [c for c in plan.tool_calls if c.name in ALLOWED_TOOLS]
            if valid_calls:
                planned_calls = valid_calls
                mode = "ai"

    if not planned_calls:
        planned_calls = _deterministic_route(clean_q)
        mode = "deterministic"

    executed: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    tool_calls_out: list[dict[str, Any]] = []
    data_out: dict[str, Any] = {}

    for call in planned_calls:
        if call.name not in ALLOWED_TOOLS:
            continue
        result = toolbox.execute_tool(call.name, call.arguments)
        executed.append((call.name, dict(call.arguments), result))
        tool_calls_out.append({"name": call.name, "arguments": dict(call.arguments)})
        data_out[call.name] = result

    answer, cited_ids = _format_answer(executed)
    return AssistantResponse(
        answer=answer,
        tool_calls=tool_calls_out,
        cited_ids=cited_ids,
        data=data_out,
        mode=mode,
    )

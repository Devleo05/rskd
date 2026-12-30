"""Shared CSV loading and KPI/risk aggregation engine for rskd.

Centralizes data loading, rolling KPI calculation, 5x5 residual heatmap
aggregation, and dynamic executive summary generation so build_dashboard.py
and build_landing.py never duplicate business logic.
"""
from __future__ import annotations

from datetime import date
import os
from pathlib import Path
from typing import Any

import pandas as pd

from kpis import AGE_BUCKETS, TARGETS, age_bucket

SEVERITIES = ["Critical", "High", "Medium"]


def load_datasets(
    data_dir: Path | str,
    findings_path: Path | str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, pd.DataFrame]:
    """Load the four core datasets from SQLite (if ``db_path``/``RSKD_DB_PATH``) or CSVs."""
    resolved_db = db_path or os.environ.get("RSKD_DB_PATH")
    if resolved_db:
        from storage.repository import RiskRepository

        return RiskRepository(resolved_db).load_dataframes()

    base = Path(data_dir)
    env_findings = os.environ.get("RSKD_FINDINGS_CSV")
    f_path = Path(findings_path) if findings_path else (Path(env_findings) if env_findings else base / "findings.csv")
    return {
        "risks": pd.read_csv(base / "risks.csv"),
        "findings": pd.read_csv(f_path, parse_dates=["opened", "due", "closed"]),
        "phishing": pd.read_csv(base / "phishing.csv", parse_dates=["campaign_date"]),
        "patching": pd.read_csv(base / "patching.csv", parse_dates=["patch_released", "patch_applied"]),
    }


def infer_as_of_date(
    findings: pd.DataFrame,
    phishing: pd.DataFrame,
    patching: pd.DataFrame,
) -> date:
    """Return the latest valid timestamp across datasets, falling back to today."""
    candidates: list[pd.Timestamp] = []
    for df, cols in (
        (findings, ("closed", "opened")),
        (phishing, ("campaign_date",)),
        (patching, ("patch_applied", "patch_released")),
    ):
        if df is None or df.empty:
            continue
        for col in cols:
            if col in df.columns:
                ts = pd.to_datetime(df[col], errors="coerce").dropna()
                if not ts.empty:
                    candidates.append(ts.max())
    if not candidates:
        return date.today()
    return max(candidates).date()


def _safe_mean(series: pd.Series, default: float = 0.0) -> float:
    valid = series.dropna()
    return float(valid.mean()) if len(valid) else default


def _safe_median_int(series: pd.Series, default: int = 0) -> int:
    valid = series.dropna()
    return int(valid.median()) if len(valid) else default


def _clamp_matrix_coord(value: Any) -> int | None:
    """Clamp numeric 5x5 matrix coordinates into [1, 5]; return None if NaN/invalid."""
    try:
        if pd.isna(value):
            return None
        num = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return max(1, min(5, num))


def build_executive_summary(
    *,
    sla_now: float,
    sla_prev: float,
    mttr_high_now: float,
    mttr_high_prev: float,
    click_now: float,
    click_prev: float,
    plat_now: int,
    plat_prev: int,
    high_risks: int,
    has_prior_quarter: bool = True,
) -> str:
    """Generate a truthful executive narrative reflecting actual metric direction."""
    if not has_prior_quarter:
        return (
            f"Current security posture snapshot: {sla_now:.0f}% of findings were remediated within SLA, "
            f"mean time to remediate High-severity findings is {mttr_high_now:.0f} days, "
            f"the phishing simulation click rate is {click_now:.0f}%, and median patch latency is {plat_now} days. "
            f"{high_risks} risks remain in the High band after treatment; the top residual risks below require "
            f"management decisions on ownership and funding."
        )

    deltas = [
        (sla_now - sla_prev, True),          # higher is better
        (mttr_high_now - mttr_high_prev, False),  # lower is better
        (click_now - click_prev, False),     # lower is better
        (plat_now - plat_prev, False),       # lower is better
    ]
    improved = sum(1 for d, up_good in deltas if d != 0 and ((d > 0) == up_good))
    worsened = sum(1 for d, up_good in deltas if d != 0 and ((d > 0) != up_good))

    if improved > 0 and worsened == 0:
        lead = "Security posture improved over the last quarter"
    elif worsened > 0 and improved == 0:
        lead = "Security posture regressed over the last quarter"
    elif improved > 0 and worsened > 0:
        lead = "Security posture was mixed over the last quarter"
    else:
        lead = "Security posture remained steady over the last quarter"

    sla_dir = "up from" if sla_now > sla_prev else "down from" if sla_now < sla_prev else "unchanged from"
    mttr_dir = "fell from" if mttr_high_now < mttr_high_prev else "rose from" if mttr_high_now > mttr_high_prev else "remained at"
    click_dir = "dropped to" if click_now < click_prev else "rose to" if click_now > click_prev else "remained at"

    mttr_clause = (
        f"mean time to remediate High-severity findings {mttr_dir} {mttr_high_now:.0f} days"
        if mttr_high_now == mttr_high_prev
        else f"mean time to remediate High-severity findings {mttr_dir} {mttr_high_prev:.0f} to {mttr_high_now:.0f} days"
    )

    return (
        f"{lead}: {sla_now:.0f}% of findings were remediated within SLA "
        f"({sla_dir} {sla_prev:.0f}%), and {mttr_clause}. "
        f"The phishing simulation click rate {click_dir} {click_now:.0f}% "
        f"(from {click_prev:.0f}% earlier) while the median patch latency is now {plat_now} days. "
        f"{high_risks} risks remain in the High band after treatment; the top residual risks below require "
        f"management decisions on ownership and funding."
    )


def compute_dashboard_metrics(
    risks: pd.DataFrame,
    findings: pd.DataFrame,
    phishing: pd.DataFrame,
    patching: pd.DataFrame,
    as_of_date: date | None = None,
) -> dict[str, Any]:
    """Compute all dashboard KPIs, rolling series, aging, heatmap, and narrative."""
    risks = risks.copy()
    findings = findings.copy()
    phishing = phishing.copy()
    patching = patching.copy()

    for col in ("opened", "due", "closed"):
        if col in findings.columns:
            findings[col] = pd.to_datetime(findings[col], errors="coerce")
    if "campaign_date" in phishing.columns:
        phishing["campaign_date"] = pd.to_datetime(phishing["campaign_date"], errors="coerce")
    for col in ("patch_released", "patch_applied"):
        if col in patching.columns:
            patching[col] = pd.to_datetime(patching[col], errors="coerce")

    as_of = as_of_date or infer_as_of_date(findings, phishing, patching)

    # --- Findings KPIs ---
    if not findings.empty:
        findings["month"] = findings["opened"].dt.to_period("M")
        findings["closed_on_time"] = findings["closed"].notna() & (findings["closed"] <= findings["due"])
        findings["resolved"] = findings["closed"].notna()
        findings["mttr"] = (findings["closed"] - findings["opened"]).dt.days
        months = sorted(findings["month"].dropna().unique())
    else:
        findings["month"] = pd.Series(dtype="object")
        findings["closed_on_time"] = pd.Series(dtype="bool")
        findings["resolved"] = pd.Series(dtype="bool")
        findings["mttr"] = pd.Series(dtype="float")
        months = []

    month_labels = [m.strftime("%b %y") for m in months]
    if len(months) >= 2:
        period_label = f"{months[0].strftime('%b %Y')} – {months[-1].strftime('%b %Y')}"
    elif len(months) == 1:
        period_label = months[0].strftime("%b %Y")
    else:
        period_label = as_of.strftime("%b %Y")

    sla_by_sev: dict[str, list[float | None]] = {}
    mttr_by_sev: dict[str, list[float | None]] = {}
    for sev in SEVERITIES:
        sla_series: list[float | None] = []
        mttr_series: list[float | None] = []
        for i, _m in enumerate(months):
            win = months[max(0, i - 2):i + 1]
            sub = findings[(findings["month"].isin(win)) & (findings["severity"] == sev)]
            res = sub[sub["resolved"]]
            sla_series.append(round(100 * _safe_mean(res["closed_on_time"]), 1) if len(res) else None)
            mttr_series.append(round(_safe_mean(res["mttr"]), 1) if len(res) else None)
        sla_by_sev[sev] = sla_series
        mttr_by_sev[sev] = mttr_series

    last3 = months[-3:] if months else []
    prev3 = months[-6:-3] if len(months) >= 4 else []
    has_prior_quarter = bool(prev3)

    res_last = findings[findings["month"].isin(last3) & findings["resolved"]] if last3 else findings.iloc[0:0]
    res_prev = findings[findings["month"].isin(prev3) & findings["resolved"]] if prev3 else findings.iloc[0:0]

    sla_now = round(100 * _safe_mean(res_last["closed_on_time"]), 1)
    sla_prev = round(100 * _safe_mean(res_prev["closed_on_time"]), 1) if len(res_prev) else sla_now

    high_last = res_last[res_last["severity"] == "High"]
    high_prev = res_prev[res_prev["severity"] == "High"]
    mttr_high_now = round(_safe_mean(high_last["mttr"]), 1)
    mttr_high_prev = round(_safe_mean(high_prev["mttr"]), 1) if len(high_prev) else mttr_high_now

    # --- Phishing KPIs ---
    if not phishing.empty:
        sent_safe = phishing["sent"].replace(0, pd.NA)
        phishing["click_rate"] = (100 * phishing["clicked"] / sent_safe).fillna(0.0).round(1)
        phishing["report_rate"] = (100 * phishing["reported"] / sent_safe).fillna(0.0).round(1)
        click_now = float(phishing["click_rate"].iloc[-1])
        click_prev = float(phishing["click_rate"].iloc[-4]) if len(phishing) >= 4 else float(phishing["click_rate"].iloc[0])
        phish_labels = [d.strftime("%b %y") if pd.notna(d) else "N/A" for d in phishing["campaign_date"]]
        phish_click_series = [float(v) for v in phishing["click_rate"]]
        phish_report_series = [float(v) for v in phishing["report_rate"]]
    else:
        click_now = 0.0
        click_prev = 0.0
        phish_labels = []
        phish_click_series = []
        phish_report_series = []

    # --- Patching KPIs ---
    if not patching.empty:
        patching["latency"] = (patching["patch_applied"] - patching["patch_released"]).dt.days
        patching["month"] = patching["patch_released"].dt.to_period("M")
        patch_months = last3 if last3 else sorted(patching["month"].dropna().unique())[-3:]
        patch_last = patching[patching["month"].isin(patch_months)]
        patch_prev = patching[patching["month"].isin(prev3)] if prev3 else patching.iloc[0:0]
        plat_now = _safe_median_int(patch_last["latency"])
        plat_prev = _safe_median_int(patch_prev["latency"], default=plat_now) if len(patch_prev) else plat_now
        patch_by_class = patch_last.groupby("asset_class")["latency"].median().dropna().sort_values()
    else:
        plat_now = 0
        plat_prev = 0
        patch_by_class = pd.Series(dtype="float")

    # --- Open findings aging ---
    open_f = findings[~findings["resolved"]].copy() if not findings.empty else findings.iloc[0:0].copy()
    if not open_f.empty:
        open_f["age"] = (pd.Timestamp(as_of) - open_f["opened"]).dt.days.fillna(0).clip(lower=0).astype(int)
        open_f["bucket"] = open_f["age"].map(age_bucket)
        aging = {
            sev: [int(((open_f["severity"] == sev) & (open_f["bucket"] == b)).sum()) for b in AGE_BUCKETS]
            for sev in SEVERITIES
        }
    else:
        aging = {sev: [0] * len(AGE_BUCKETS) for sev in SEVERITIES}

    # --- 5x5 Residual risk heatmap & top risks ---
    heat = [[0] * 5 for _ in range(5)]  # heat[impact-1][likelihood-1]
    heat_items: list[list[list[str]]] = [[[] for _ in range(5)] for _ in range(5)]
    for _, r in risks.iterrows():
        li = _clamp_matrix_coord(r.get("residual_likelihood"))
        im = _clamp_matrix_coord(r.get("residual_impact"))
        if li is None or im is None:
            continue
        heat[im - 1][li - 1] += 1
        heat_items[im - 1][li - 1].append(f'{r.get("id", "")} {r.get("threat", "")}'.strip())

    if not risks.empty and "residual_score" in risks.columns:
        sorted_risks = risks.sort_values("residual_score", ascending=False)
        top5 = sorted_risks.head(5)
        high_risks = int((pd.to_numeric(risks["residual_score"], errors="coerce").fillna(0) >= 15).sum())
    else:
        sorted_risks = risks
        top5 = risks
        high_risks = 0

    summary = build_executive_summary(
        sla_now=sla_now,
        sla_prev=sla_prev,
        mttr_high_now=mttr_high_now,
        mttr_high_prev=mttr_high_prev,
        click_now=click_now,
        click_prev=click_prev,
        plat_now=plat_now,
        plat_prev=plat_prev,
        high_risks=high_risks,
        has_prior_quarter=has_prior_quarter,
    )

    payload = {
        "months": month_labels,
        "sla": sla_by_sev,
        "mttr": mttr_by_sev,
        "aging": {"buckets": AGE_BUCKETS, "data": aging},
        "phishing": {
            "labels": phish_labels,
            "click": phish_click_series,
            "report": phish_report_series,
        },
        "patch": {
            "labels": list(patch_by_class.index),
            "values": [int(v) for v in patch_by_class.values],
        },
        "heat": heat,
        "heatItems": heat_items,
        "targets": {
            "sla": TARGETS["sla_pct"]["target"],
            "click": TARGETS["phish_click"]["target"],
            "patch": TARGETS["patch_latency"]["target"],
        },
    }

    return {
        "as_of_date": as_of,
        "period_label": period_label,
        "months": months,
        "month_labels": month_labels,
        "sla_by_sev": sla_by_sev,
        "mttr_by_sev": mttr_by_sev,
        "sla_now": sla_now,
        "sla_prev": sla_prev,
        "mttr_high_now": mttr_high_now,
        "mttr_high_prev": mttr_high_prev,
        "click_now": click_now,
        "click_prev": click_prev,
        "plat_now": plat_now,
        "plat_prev": plat_prev,
        "aging": aging,
        "heat": heat,
        "heat_items": heat_items,
        "risks": risks,
        "sorted_risks": sorted_risks,
        "top5": top5,
        "high_risks": high_risks,
        "n_risks": len(risks),
        "n_findings": len(findings),
        "n_campaigns": len(phishing),
        "n_patches": len(patching),
        "summary": summary,
        "payload": payload,
    }


def load_and_compute(
    data_dir: Path | str,
    as_of_date: date | None = None,
    findings_path: Path | str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Load datasets from SQLite or CSVs and compute all dashboard & preview metrics."""
    ds = load_datasets(data_dir, findings_path=findings_path, db_path=db_path)
    return compute_dashboard_metrics(
        ds["risks"], ds["findings"], ds["phishing"], ds["patching"], as_of_date=as_of_date
    )

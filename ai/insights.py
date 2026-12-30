"""AI-assisted (with deterministic fallback) risk insights & ISO 27001 recommendations."""
from __future__ import annotations

from typing import Any, Literal, Mapping, Sequence

from pydantic import BaseModel, Field

from ai.provider import LLMProvider, get_default_provider, sanitize_untrusted_text
from kpis import TARGETS, risk_band, tile_status


class RemediationRecommendation(BaseModel):
    risk_id: str
    iso_ref: str
    action: str
    rationale: str


class _LLMRiskInsights(BaseModel):
    executive_narrative: str = Field(..., min_length=1)
    trend_explanations: list[str] = Field(default_factory=list)
    recommendations: list[RemediationRecommendation] = Field(default_factory=list)
    cited_risk_ids: list[str] = Field(default_factory=list)


class RiskInsights(BaseModel):
    """Grounded risk insights & remediation recommendations."""

    mode: Literal["ai", "deterministic"]
    executive_narrative: str
    trend_explanations: list[str]
    recommendations: list[RemediationRecommendation]
    cited_risk_ids: list[str]


def _deterministic_insights(
    kpi_snapshot: Mapping[str, Any],
    top_risks: Sequence[Mapping[str, Any]],
) -> RiskInsights:
    sla_now = float(kpi_snapshot.get("sla_now", 0.0))
    sla_prev = float(kpi_snapshot.get("sla_prev", sla_now))
    mttr_now = float(kpi_snapshot.get("mttr_high_now", 0.0))
    mttr_prev = float(kpi_snapshot.get("mttr_high_prev", mttr_now))
    click_now = float(kpi_snapshot.get("click_now", 0.0))
    click_prev = float(kpi_snapshot.get("click_prev", click_now))
    plat_now = int(kpi_snapshot.get("plat_now", 0))
    plat_prev = int(kpi_snapshot.get("plat_prev", plat_now))

    trends = [
        f"SLA Compliance is {sla_now:.1f}% (prior: {sla_prev:.1f}%, status: {tile_status('sla_pct', sla_now)}, {TARGETS['sla_pct']['label']}).",
        f"High-severity MTTR is {mttr_now:.1f}d (prior: {mttr_prev:.1f}d, status: {tile_status('mttr_high', mttr_now)}, {TARGETS['mttr_high']['label']}).",
        f"Phishing click rate is {click_now:.1f}% (prior: {click_prev:.1f}%, status: {tile_status('phish_click', click_now)}, {TARGETS['phish_click']['label']}).",
        f"Median patch latency is {plat_now}d (prior: {plat_prev}d, status: {tile_status('patch_latency', plat_now)}, {TARGETS['patch_latency']['label']}).",
    ]

    recs: list[RemediationRecommendation] = []
    cited_ids: list[str] = []
    for r in list(top_risks)[:5]:
        rid = str(r.get("id", "")).strip()
        if not rid:
            continue
        cited_ids.append(rid)
        score = int(r.get("residual_score", 0))
        band = risk_band(score)
        iso_ref = str(r.get("iso_ref", "A.5.1")).strip() or "A.5.1"
        controls = str(r.get("controls", "")).strip() or "Implement targeted mitigating controls"
        recs.append(
            RemediationRecommendation(
                risk_id=rid,
                iso_ref=iso_ref,
                action=f"Prioritize {controls} on {r.get('asset', 'affected asset')} (ISO 27001 {iso_ref}).",
                rationale=f"Residual score {score} ({band} band) for threat '{r.get('threat', 'unknown')}' owned by {r.get('owner', 'Unassigned')}.",
            )
        )

    narrative = str(kpi_snapshot.get("summary") or "Deterministic KPI snapshot computed.")
    return RiskInsights(
        mode="deterministic",
        executive_narrative=narrative,
        trend_explanations=trends,
        recommendations=recs,
        cited_risk_ids=cited_ids,
    )


def generate_risk_insights(
    kpi_snapshot: Mapping[str, Any],
    top_risks: Sequence[Mapping[str, Any]],
    provider: LLMProvider | None = None,
) -> RiskInsights:
    """Explain KPI trends and recommend ISO 27001-mapped actions grounded in passed metrics."""
    active_provider = provider if provider is not None else get_default_provider()
    fallback = _deterministic_insights(kpi_snapshot, top_risks)

    if not active_provider.is_enabled:
        return fallback

    valid_risk_ids = {str(r.get("id", "")).strip() for r in top_risks if r.get("id")}
    grounded_kpis = {
        "sla_now": kpi_snapshot.get("sla_now"),
        "sla_prev": kpi_snapshot.get("sla_prev"),
        "mttr_high_now": kpi_snapshot.get("mttr_high_now"),
        "mttr_high_prev": kpi_snapshot.get("mttr_high_prev"),
        "click_now": kpi_snapshot.get("click_now"),
        "click_prev": kpi_snapshot.get("click_prev"),
        "plat_now": kpi_snapshot.get("plat_now"),
        "plat_prev": kpi_snapshot.get("plat_prev"),
        "high_risks": kpi_snapshot.get("high_risks"),
        "n_risks": kpi_snapshot.get("n_risks"),
        "n_findings": kpi_snapshot.get("n_findings"),
    }
    sanitized_risks = [
        {
            "id": str(r.get("id", "")),
            "asset": sanitize_untrusted_text(r.get("asset", ""), 80),
            "threat": sanitize_untrusted_text(r.get("threat", ""), 120),
            "iso_ref": sanitize_untrusted_text(r.get("iso_ref", ""), 20),
            "residual_score": int(r.get("residual_score", 0)),
            "residual_band": risk_band(int(r.get("residual_score", 0))),
            "treatment": sanitize_untrusted_text(r.get("treatment", ""), 30),
            "controls": sanitize_untrusted_text(r.get("controls", ""), 160),
            "owner": sanitize_untrusted_text(r.get("owner", ""), 60),
        }
        for r in list(top_risks)[:10]
    ]

    system_prompt = (
        "You are a senior GRC & cybersecurity risk advisor. Explain why KPIs are trending "
        "up or down and recommend concrete remediation actions mapped to ISO/IEC 27001 Annex A controls. "
        "Use ONLY the exact metrics and risk IDs supplied in the JSON payload."
    )
    llm_out = active_provider.generate_structured(
        system_prompt=system_prompt,
        user_payload={"kpi_snapshot": grounded_kpis, "top_risks": sanitized_risks},
        response_model=_LLMRiskInsights,
    )
    if llm_out is None:
        return fallback

    # Ground recommendations and cited risk IDs to real top_risks IDs
    grounded_recs = [rec for rec in llm_out.recommendations if rec.risk_id in valid_risk_ids]
    if not grounded_recs:
        grounded_recs = fallback.recommendations

    grounded_ids = [rid for rid in llm_out.cited_risk_ids if rid in valid_risk_ids]
    if not grounded_ids:
        grounded_ids = fallback.cited_risk_ids

    return RiskInsights(
        mode="ai",
        executive_narrative=llm_out.executive_narrative.strip(),
        trend_explanations=llm_out.trend_explanations or fallback.trend_explanations,
        recommendations=grounded_recs,
        cited_risk_ids=grounded_ids,
    )

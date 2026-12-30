from datetime import date
import re

import pandas as pd

import analytics
import build_dashboard
from kpis import TARGETS, tile_status


def _sample_frames(
    *,
    risk_rows=None,
    finding_rows=None,
    phishing_rows=None,
    patching_rows=None,
):
    risks = pd.DataFrame(
        risk_rows
        if risk_rows is not None
        else [
            {
                "id": "R-001",
                "asset": "API Gateway",
                "threat": "Credential stuffing",
                "vulnerability": "No MFA",
                "iso_ref": "A.5.17",
                "likelihood": 4,
                "impact": 4,
                "inherent_score": 16,
                "owner": "CISO",
                "treatment": "Mitigate",
                "controls": "MFA",
                "residual_likelihood": 3,
                "residual_impact": 4,
                "residual_score": 12,
                "status": "Open",
                "next_review": "2026-12-01",
            }
        ]
    )
    findings = pd.DataFrame(
        finding_rows
        if finding_rows is not None
        else [
            {
                "id": "F-0001",
                "source": "Scanner",
                "severity": "High",
                "opened": "2026-09-01",
                "due": "2026-10-01",
                "closed": "2026-09-10",
                "owner": "CISO",
            }
        ]
    )
    phishing = pd.DataFrame(
        phishing_rows
        if phishing_rows is not None
        else [
            {
                "campaign_date": "2026-09-01",
                "sent": 100,
                "clicked": 8,
                "reported": 35,
            }
        ]
    )
    patching = pd.DataFrame(
        patching_rows
        if patching_rows is not None
        else [
            {
                "asset_class": "Servers",
                "patch_released": "2026-09-01",
                "patch_applied": "2026-09-08",
            }
        ]
    )
    return risks, findings, phishing, patching


def test_xss_and_script_injection_escaped_in_dashboard_html():
    xss_asset = '<img src=x onerror="alert(1)">'
    xss_threat = '</script><script>alert("xss")</script>'
    risks, findings, phishing, patching = _sample_frames(
        risk_rows=[
            {
                "id": "R-999",
                "asset": xss_asset,
                "threat": xss_threat,
                "vulnerability": "<b>bad</b>",
                "iso_ref": "A.8.8",
                "likelihood": 5,
                "impact": 5,
                "inherent_score": 25,
                "owner": "Alice & Bob",
                "treatment": "Mitigate",
                "controls": "WAF",
                "residual_likelihood": 4,
                "residual_impact": 5,
                "residual_score": 20,
                "status": "Open",
                "next_review": "2026-12-01",
            }
        ]
    )
    metrics = analytics.compute_dashboard_metrics(
        risks, findings, phishing, patching, as_of_date=date(2026, 9, 30)
    )
    rendered = build_dashboard.render_dashboard_html(metrics)

    assert xss_asset not in rendered
    assert '&lt;img src=x onerror=&quot;alert(1)&quot;&gt;' in rendered
    assert '</script><script>alert("xss")</script>' not in rendered
    assert "\\u003c/script\\u003e\\u003cscript\\u003e" in rendered
    assert not re.search(r"__[A-Z0-9_]+__", rendered)


def test_small_partial_datasets_and_out_of_range_heatmap_coords():
    # Only 2 months of findings (<6), 2 phishing campaigns (<4), empty patching,
    # and out-of-range residual likelihood/impact values (0 and 9).
    risks, findings, phishing, patching = _sample_frames(
        risk_rows=[
            {
                "id": "R-101",
                "asset": "DB",
                "threat": "Leak",
                "vulnerability": "Public",
                "iso_ref": "A.8.9",
                "likelihood": 5,
                "impact": 5,
                "inherent_score": 25,
                "owner": "CISO",
                "treatment": "Mitigate",
                "controls": "ACL",
                "residual_likelihood": 0,
                "residual_impact": 9,
                "residual_score": 20,
                "status": "Open",
                "next_review": "2026-12-01",
            }
        ],
        finding_rows=[
            {
                "id": "F-1",
                "source": "Audit",
                "severity": "High",
                "opened": "2026-08-05",
                "due": "2026-09-04",
                "closed": "2026-08-20",
                "owner": "CISO",
            },
            {
                "id": "F-2",
                "source": "Audit",
                "severity": "Critical",
                "opened": "2026-09-05",
                "due": "2026-09-12",
                "closed": "",
                "owner": "CISO",
            },
        ],
        phishing_rows=[
            {"campaign_date": "2026-08-01", "sent": 100, "clicked": 12, "reported": 20},
            {"campaign_date": "2026-09-01", "sent": 100, "clicked": 9, "reported": 30},
        ],
        patching_rows=[],
    )
    # Empty patching DataFrame with expected columns
    patching = pd.DataFrame(columns=["asset_class", "patch_released", "patch_applied"])

    metrics = analytics.compute_dashboard_metrics(risks, findings, phishing, patching)
    assert metrics["sla_now"] == 100.0
    assert metrics["click_now"] == 9.0
    assert metrics["click_prev"] == 12.0
    assert metrics["plat_now"] == 0
    # Clamped (0 -> 1, 9 -> 5) => heat[4][0] == 1
    assert metrics["heat"][4][0] == 1
    assert sum(sum(row) for row in metrics["heat"]) == 1
    assert metrics["as_of_date"] == date(2026, 9, 5)
    assert "Current security posture snapshot" in metrics["summary"]

    rendered = build_dashboard.render_dashboard_html(metrics)
    assert "2026-09-05" in rendered
    assert "Aug 2026 – Sep 2026" in rendered


def test_dynamic_executive_summary_directions():
    improved = analytics.build_executive_summary(
        sla_now=92.0, sla_prev=75.0,
        mttr_high_now=18.0, mttr_high_prev=32.0,
        click_now=7.0, click_prev=14.0,
        plat_now=10, plat_prev=18,
        high_risks=3, has_prior_quarter=True,
    )
    assert improved.startswith("Security posture improved over the last quarter")
    assert "up from 75%" in improved
    assert "fell from 32 to 18 days" in improved

    regressed = analytics.build_executive_summary(
        sla_now=68.0, sla_prev=88.0,
        mttr_high_now=42.0, mttr_high_prev=24.0,
        click_now=18.0, click_prev=9.0,
        plat_now=25, plat_prev=12,
        high_risks=9, has_prior_quarter=True,
    )
    assert regressed.startswith("Security posture regressed over the last quarter")
    assert "down from 88%" in regressed
    assert "rose from 24 to 42 days" in regressed
    assert "rose to 18%" in regressed

    mixed = analytics.build_executive_summary(
        sla_now=92.0, sla_prev=80.0,
        mttr_high_now=35.0, mttr_high_prev=22.0,
        click_now=8.0, click_prev=8.0,
        plat_now=12, plat_prev=12,
        high_risks=4, has_prior_quarter=True,
    )
    assert mixed.startswith("Security posture was mixed over the last quarter")

    steady = analytics.build_executive_summary(
        sla_now=90.0, sla_prev=90.0,
        mttr_high_now=20.0, mttr_high_prev=20.0,
        click_now=8.0, click_prev=8.0,
        plat_now=12, plat_prev=12,
        high_risks=2, has_prior_quarter=True,
    )
    assert steady.startswith("Security posture remained steady over the last quarter")


def test_phishing_target_label_matches_rule():
    assert "≤ 10%" in TARGETS["phish_click"]["label"]
    assert tile_status("phish_click", 10) == "good"
    assert tile_status("phish_click", 10.1) == "warn"

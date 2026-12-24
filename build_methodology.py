#!/usr/bin/env python3
"""Render the Interactive Risk Methodology page (dist/methodology.html and docs/methodology.html).

Derives all severity classifications, 5x5 matrix bands, SLA deadlines, and KPI targets
directly from kpis.py so business logic is never duplicated.
"""
import json
from pathlib import Path

from kpis import AGE_BUCKETS, SLA_DAYS, TARGETS, risk_band

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DOCS = ROOT / "docs"
DIST.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

LIKELIHOOD_LABELS = {
    1: ("Rare", "Not expected within 5 years"),
    2: ("Unlikely", "Once in 2–5 years"),
    3: ("Possible", "Once a year"),
    4: ("Likely", "Several times a year"),
    5: ("Almost certain", "Monthly or more"),
}

IMPACT_LABELS = {
    1: ("Negligible", "No measurable business effect"),
    2: ("Minor", "Limited effect, handled within team"),
    3: ("Moderate", "Noticeable disruption or cost"),
    4: ("Major", "Serious disruption, regulatory interest"),
    5: ("Severe", "Threatens business objectives"),
}

BAND_GUIDANCE = {
    "Low": "Accept or monitor under standard controls; review annually.",
    "Medium": "Documented treatment plan required with a named owner; review quarterly.",
    "High": "Named executive owner, funded remediation or compensating control, and management visibility required.",
}


def build_matrix_model():
    """Compute all 25 likelihood x impact cells and band distribution using kpis.risk_band."""
    cells = []
    band_by_score = {}
    counts = {"Low": 0, "Medium": 0, "High": 0}
    for impact in range(5, 0, -1):
        for likelihood in range(1, 6):
            score = likelihood * impact
            band = risk_band(score)
            band_by_score[score] = band
            counts[band] += 1
            cells.append({
                "likelihood": likelihood,
                "impact": impact,
                "score": score,
                "band": band,
            })
    return {
        "cells": cells,
        "bandByScore": band_by_score,
        "counts": counts,
        "likelihoodLabels": LIKELIHOOD_LABELS,
        "impactLabels": IMPACT_LABELS,
        "bandGuidance": BAND_GUIDANCE,
    }


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Risk Methodology – RiskOps</title>
<meta name="description" content="Interactive cybersecurity risk assessment methodology: 5x5 risk calculator, severity heatmap, inherent vs. residual risk comparison, treatment lifecycle, and KPI formulas.">
<style>
:root {
  color-scheme: light;
  --color-background: #f5f3eb;
  --color-surface: #fffef8;
  --color-surface-elevated: #e9e6da;
  --color-surface-hover: #ece9df;
  --color-accent-tint: #eae5f3;

  --color-primary: #7755ab;
  --color-primary-soft: #ae99e7;
  --color-primary-hover: #594082;
  --color-secondary: #c0f75b;
  --color-secondary-hover: #d3ff89;
  --color-coral: #f0b493;
  --color-on-secondary: #20221f;

  --color-text-primary: #20221f;
  --color-text-secondary: #474b40;
  --color-text-muted: #62675a;

  --color-border: #d5d3c8;
  --color-border-strong: #20221f;
  --color-grid: #c4c9b7;
  --color-shadow: rgba(32, 34, 31, 0.14);

  --color-critical: #913c23;
  --color-critical-bg: #f8d7c5;
  --color-high: #92623c;
  --color-warning: #f59e0b;
  --color-warning-bg: #f5e6c8;
  --color-warning-ink: #20221f;
  --color-success: #4f6d2c;
  --color-success-bg: #e0edc3;
  --color-badge-ink: #fffef8;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --color-background: #14171b;
    --color-surface: #20221f;
    --color-surface-elevated: #2b2e29;
    --color-surface-hover: #3b393e;
    --color-accent-tint: rgba(174, 153, 231, 0.14);

    --color-primary: #ae99e7;
    --color-primary-soft: #bca5ec;
    --color-primary-hover: #8b68c0;
    --color-secondary: #c0f75b;
    --color-secondary-hover: #d3ff89;
    --color-coral: #f0b493;
    --color-on-secondary: #20221f;

    --color-text-primary: #f5f3eb;
    --color-text-secondary: #d1d7c6;
    --color-text-muted: #939b84;

    --color-border: rgba(245, 243, 235, 0.12);
    --color-border-strong: #c0f75b;
    --color-grid: #343832;
    --color-shadow: rgba(0, 0, 0, 0.45);

    --color-critical: #f87171;
    --color-critical-bg: rgba(239, 68, 68, 0.20);
    --color-high: #f0b493;
    --color-warning: #f59e0b;
    --color-warning-bg: rgba(245, 158, 11, 0.20);
    --color-warning-ink: #f5f3eb;
    --color-success: #c0f75b;
    --color-success-bg: rgba(192, 247, 91, 0.16);
    --color-badge-ink: #14171b;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --color-background: #14171b;
  --color-surface: #20221f;
  --color-surface-elevated: #2b2e29;
  --color-surface-hover: #3b393e;
  --color-accent-tint: rgba(174, 153, 231, 0.14);

  --color-primary: #ae99e7;
  --color-primary-soft: #bca5ec;
  --color-primary-hover: #8b68c0;
  --color-secondary: #c0f75b;
  --color-secondary-hover: #d3ff89;
  --color-coral: #f0b493;
  --color-on-secondary: #20221f;

  --color-text-primary: #f5f3eb;
  --color-text-secondary: #d1d7c6;
  --color-text-muted: #939b84;

  --color-border: rgba(245, 243, 235, 0.12);
  --color-border-strong: #c0f75b;
  --color-grid: #343832;
  --color-shadow: rgba(0, 0, 0, 0.45);

  --color-critical: #f87171;
  --color-critical-bg: rgba(239, 68, 68, 0.20);
  --color-high: #f0b493;
  --color-warning: #f59e0b;
  --color-warning-bg: rgba(245, 158, 11, 0.20);
  --color-warning-ink: #f5f3eb;
  --color-success: #c0f75b;
  --color-success-bg: rgba(192, 247, 91, 0.16);
  --color-badge-ink: #14171b;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
::selection { background: var(--color-primary-soft); color: var(--color-on-secondary); }
body {
  margin: 0;
  background: var(--color-background);
  color: var(--color-text-primary);
  font: 14.5px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif;
}
a { color: var(--color-primary); }
a:focus-visible, button:focus-visible, select:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

/* Top Bar */
.topbar {
  position: sticky; top: 0; z-index: 50;
  background: var(--color-background);
  border-bottom: 1px solid var(--color-border);
}
.topbar-inner {
  max-width: 1180px; margin: 0 auto; padding: 10px 20px;
  display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
}
.brand {
  display: inline-flex; align-items: center; gap: 8px;
  font-weight: 700; font-size: 15.5px; color: var(--color-text-primary); text-decoration: none;
}
.brand-mark {
  display: inline-grid; place-items: center; width: 25px; height: 25px; border-radius: 6px;
  background: var(--color-secondary); color: var(--color-on-secondary);
  border: 1px solid var(--color-border-strong); font-size: 12.5px; font-weight: 800;
}
.top-links { display: flex; gap: 16px; margin-left: auto; flex-wrap: wrap; }
.top-links a { text-decoration: none; color: var(--color-text-secondary); font-size: 13.5px; font-weight: 500; }
.top-links a:hover, .top-links a.current { color: var(--color-primary); font-weight: 600; }
#themeBtn {
  border: 1px solid var(--color-border); background: var(--color-surface);
  color: var(--color-text-secondary); border-radius: 8px; padding: 5px 11px;
  cursor: pointer; font: inherit; font-size: 13px;
}
#themeBtn:hover { background: var(--color-secondary); color: var(--color-on-secondary); border-color: var(--color-border-strong); }

.wrap { max-width: 1180px; margin: 0 auto; padding: 0 20px; }

/* Page Header & Sub-nav */
.hero { padding: 36px 0 24px; border-bottom: 1px solid var(--color-border); }
.eyebrow {
  display: inline-block; padding: 3px 10px; border-radius: 999px;
  background: var(--color-accent-tint); color: var(--color-primary);
  border: 1px solid var(--color-border); font-size: 12px; font-weight: 600; margin-bottom: 10px;
}
.hero h1 { font-size: clamp(26px, 3.2vw, 36px); line-height: 1.15; margin: 0 0 8px; letter-spacing: -0.02em; }
.hero p { margin: 0 0 16px; max-width: 740px; color: var(--color-text-secondary); font-size: 15px; }
.subnav { display: flex; flex-wrap: wrap; gap: 8px; }
.subnav a {
  text-decoration: none; font-size: 12.5px; font-weight: 600; padding: 5px 11px;
  border-radius: 999px; background: var(--color-surface); border: 1px solid var(--color-border);
  color: var(--color-text-secondary);
}
.subnav a:hover { background: var(--color-accent-tint); color: var(--color-primary); border-color: var(--color-primary); }

section { padding: 36px 0; border-bottom: 1px solid var(--color-border); scroll-margin-top: 64px; }
.sec-head { margin-bottom: 18px; max-width: 760px; }
.sec-head h2 { font-size: 21px; margin: 0 0 6px; letter-spacing: -0.015em; }
.sec-head p { margin: 0; color: var(--color-text-secondary); font-size: 14px; }

.grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.card {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 18px;
}
.card h3 { font-size: 15px; margin: 0 0 6px; }
.card p { margin: 0; color: var(--color-text-secondary); font-size: 13.5px; }

/* Step cards */
.step-tag {
  display: inline-block; font-size: 11px; font-weight: 700; color: var(--color-primary);
  background: var(--color-accent-tint); padding: 2px 7px; border-radius: 4px; margin-bottom: 6px;
}

/* Interactive Calculator */
.calc-grid { display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 18px; align-items: stretch; }
.scale-group { margin-bottom: 16px; }
.scale-label { display: flex; justify-content: space-between; font-size: 13px; font-weight: 600; margin-bottom: 8px; }
.scale-label span { color: var(--color-primary); }
.scale-btns { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; }
.scale-btn {
  padding: 9px 6px; border-radius: 8px; border: 1px solid var(--color-border);
  background: var(--color-background); color: var(--color-text-primary);
  cursor: pointer; font: inherit; font-size: 13px; font-weight: 600; text-align: center;
}
.scale-btn small { display: block; font-size: 10.5px; font-weight: 500; color: var(--color-text-muted); margin-top: 2px; }
.scale-btn:hover { border-color: var(--color-primary); background: var(--color-accent-tint); }
.scale-btn.active {
  background: var(--color-secondary); color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}
.scale-btn.active small { color: var(--color-on-secondary); }

.result-panel {
  display: flex; flex-direction: column; justify-content: space-between;
  background: var(--color-background); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 18px;
}
.score-row { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin-bottom: 10px; }
.score-num { font-size: 42px; font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; }
.sev-pill {
  display: inline-block; padding: 5px 12px; border-radius: 999px;
  font-size: 13px; font-weight: 700; border: 1px solid transparent;
}
.sev-Low { background: var(--color-success-bg); color: var(--color-success); border-color: var(--color-success); }
.sev-Medium { background: var(--color-warning-bg); color: var(--color-warning-ink); border-color: var(--color-warning); }
.sev-High { background: var(--color-critical-bg); color: var(--color-critical); border-color: var(--color-critical); }

.meter-track {
  height: 10px; border-radius: 999px; background: var(--color-surface-elevated);
  overflow: hidden; margin: 10px 0 12px; border: 1px solid var(--color-border);
}
.meter-fill { height: 100%; border-radius: 999px; transition: width 0.2s ease; }
.fill-Low { background: var(--color-success); }
.fill-Medium { background: var(--color-warning); }
.fill-High { background: var(--color-critical); }
.result-formula {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12.5px; color: var(--color-text-muted); margin-bottom: 8px;
}

/* Interactive 5x5 Heatmap */
.heat-wrap { display: grid; grid-template-columns: 1.2fr 0.8fr; gap: 18px; align-items: start; }
.heat-grid { display: grid; grid-template-columns: 28px repeat(5, 1fr); gap: 5px; }
.h-axis {
  display: flex; align-items: center; justify-content: center;
  font-size: 11.5px; font-weight: 600; color: var(--color-text-muted);
}
.h-cell {
  aspect-ratio: 1.65; border-radius: 7px; border: 2px solid transparent;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  cursor: pointer; font: inherit; font-weight: 700; font-size: 15px;
  font-variant-numeric: tabular-nums;
}
.h-cell small { font-size: 10px; font-weight: 600; opacity: 0.85; }
.h-cell.band-Low { background: var(--color-success-bg); color: var(--color-success); }
.h-cell.band-Medium { background: var(--color-warning-bg); color: var(--color-warning-ink); }
.h-cell.band-High { background: var(--color-critical-bg); color: var(--color-critical); }
.h-cell:hover { border-color: var(--color-primary); }
.h-cell.selected { border-color: var(--color-border-strong); box-shadow: 0 0 0 2px var(--color-primary); }
.heat-axes-note {
  display: flex; justify-content: space-between; margin-top: 8px;
  font-size: 11.5px; color: var(--color-text-muted);
}
.legend { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 12px; font-size: 12.5px; color: var(--color-text-secondary); }
.legend-item { display: inline-flex; align-items: center; gap: 6px; }
.swatch { width: 12px; height: 12px; border-radius: 3px; border: 1px solid var(--color-border); }

/* Distribution bar */
.dist-bar {
  display: flex; height: 26px; border-radius: 8px; overflow: hidden;
  border: 1px solid var(--color-border); margin: 12px 0 8px;
}
.dist-seg {
  display: flex; align-items: center; justify-content: center;
  font-size: 11.5px; font-weight: 700;
}

/* Inherent vs Residual Comparison */
.sample-badge {
  display: inline-block; font-size: 11px; font-weight: 600;
  padding: 2px 8px; border-radius: 999px;
  background: var(--color-surface-elevated); color: var(--color-text-muted);
  border: 1px solid var(--color-border); margin-left: 8px; vertical-align: middle;
}
.cmp-row { margin-top: 10px; }
.cmp-label { display: flex; justify-content: space-between; font-size: 12px; color: var(--color-text-secondary); margin-bottom: 4px; }
.cmp-track { height: 10px; background: var(--color-surface-elevated); border-radius: 999px; overflow: hidden; }
.cmp-fill { height: 100%; border-radius: 999px; }
.reduction-pill {
  display: inline-block; margin-top: 10px; font-size: 12px; font-weight: 700;
  color: var(--color-success); background: var(--color-success-bg);
  padding: 3px 9px; border-radius: 999px;
}

/* Formula & KPI Cards */
.formula {
  background: var(--color-accent-tint); border-left: 3px solid var(--color-primary);
  padding: 9px 12px; border-radius: 0 6px 6px 0; margin: 10px 0;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.3px;
  overflow-x: auto;
}
.kpi-meta { font-size: 12.5px; color: var(--color-text-muted); margin-top: 8px; }
.kpi-meta strong { color: var(--color-text-primary); }

/* Treatment lifecycle flow */
.flow { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin-bottom: 16px; }
.flow-node {
  background: var(--color-surface-elevated); border: 1px solid var(--color-border);
  border-radius: 8px; padding: 10px 12px; text-align: center; font-size: 12.5px; font-weight: 600;
}
.flow-node small { display: block; font-weight: 400; color: var(--color-text-muted); margin-top: 3px; font-size: 11.5px; }

footer { padding: 28px 0 40px; color: var(--color-text-muted); font-size: 13px; }
.footer-row { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.footer-row a { text-decoration: none; color: var(--color-text-secondary); margin-left: 14px; }
.footer-row a:hover { color: var(--color-primary); }

@media (max-width: 900px) {
  .calc-grid, .heat-wrap, .grid-2 { grid-template-columns: 1fr; }
  .grid-4 { grid-template-columns: repeat(2, 1fr); }
  .flow { grid-template-columns: 1fr; }
}
@media (max-width: 600px) {
  .grid-4 { grid-template-columns: 1fr; }
  .scale-btns { grid-template-columns: repeat(5, 1fr); gap: 4px; }
  .scale-btn small { display: none; }
}
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="./index.html">
      <span class="brand-mark" aria-hidden="true">R</span>
      <span>RiskOps</span>
    </a>
    <nav class="top-links" aria-label="Primary navigation">
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html">Documentation</a>
      <a href="./methodology.html" class="current" aria-current="page">Methodology</a>
      <a href="./architecture.html">Architecture</a>
      <a href="./playground.html">Playground</a>
    </nav>
    <button id="themeBtn" type="button" aria-label="Toggle color theme">Toggle theme</button>
  </div>
</header>

<main>
  <div class="hero">
    <div class="wrap">
      <span class="eyebrow">ISO 27005 · NIST SP 800-30 · kpis.py Rules</span>
      <h1>Cybersecurity Risk Methodology</h1>
      <p>
        How RiskOps identifies, quantifies, classifies, and treats cybersecurity risks — powered directly by
        the exact scoring thresholds and KPI formulas implemented in <code>kpis.py</code> and <code>build_dashboard.py</code>.
      </p>
      <nav class="subnav" aria-label="Methodology sections">
        <a href="#assessment">1. Assessment Process</a>
        <a href="#calculator">2. Risk Calculator</a>
        <a href="#heatmap">3. 5×5 Heatmap</a>
        <a href="#inherent-residual">4. Inherent vs. Residual</a>
        <a href="#treatment">5. Treatment Lifecycle</a>
        <a href="#kpi-methodology">6. KPI Methodology</a>
      </nav>
    </div>
  </div>

  <!-- 1. Risk assessment methodology -->
  <section id="assessment">
    <div class="wrap">
      <div class="sec-head">
        <h2>1. Risk Assessment Methodology</h2>
        <p>Every risk in <code>data/risks.csv</code> moves through eight structured steps from asset discovery to residual treatment.</p>
      </div>
      <div class="grid-4">
        <div class="card"><span class="step-tag">Step 1</span><h3>Asset Identification</h3><p>Catalog high-value business and technical assets (web portals, REST APIs, Active Directory, cloud accounts, databases).</p></div>
        <div class="card"><span class="step-tag">Step 2</span><h3>Threat Identification</h3><p>Identify credible threat scenarios such as credential stuffing, phishing takeover, ransomware, or cloud misconfiguration.</p></div>
        <div class="card"><span class="step-tag">Step 3</span><h3>Vulnerability Identification</h3><p>Pinpoint exploitable weaknesses: reused passwords, delayed patching, missing SAST/secret scanning, or excessive privileges.</p></div>
        <div class="card"><span class="step-tag">Step 4</span><h3>Likelihood Assessment</h3><p>Rate probability on a 1–5 scale from <em>Rare</em> (1) to <em>Almost certain</em> (5) based on threat frequency and exposure.</p></div>
        <div class="card"><span class="step-tag">Step 5</span><h3>Impact Assessment</h3><p>Rate business consequence on a 1–5 scale from <em>Negligible</em> (1) to <em>Severe</em> (5) across operational and regulatory effect.</p></div>
        <div class="card"><span class="step-tag">Step 6</span><h3>Risk Calculation</h3><p>Compute <code>Score = Likelihood × Impact</code> (1–25) for both inherent (pre-control) and residual (post-control) states.</p></div>
        <div class="card"><span class="step-tag">Step 7</span><h3>Risk Classification</h3><p>Classify via <code>kpis.risk_band(score)</code>: <strong>Low</strong> (1–6), <strong>Medium</strong> (8–12), or <strong>High</strong> (15–25).</p></div>
        <div class="card"><span class="step-tag">Step 8</span><h3>Risk Treatment</h3><p>Assign an accountable owner and apply Avoid, Mitigate, Transfer, or Accept with documented controls and review dates.</p></div>
      </div>
    </div>
  </section>

  <!-- 2. Interactive risk calculator -->
  <section id="calculator">
    <div class="wrap">
      <div class="sec-head">
        <h2>2. Interactive Risk Calculator</h2>
        <p>Select Likelihood (1–5) and Impact (1–5) to calculate the risk score and severity band using the exact thresholds from <code>kpis.risk_band()</code>.</p>
      </div>
      <div class="card calc-grid">
        <div>
          <div class="scale-group">
            <div class="scale-label">Likelihood (1–5) <span id="likLabel">3 · Possible</span></div>
            <div class="scale-btns" id="likBtns" role="radiogroup" aria-label="Likelihood score 1 to 5"></div>
          </div>
          <div class="scale-group" style="margin-bottom:0">
            <div class="scale-label">Impact (1–5) <span id="impLabel">4 · Major</span></div>
            <div class="scale-btns" id="impBtns" role="radiogroup" aria-label="Impact score 1 to 5"></div>
          </div>
        </div>
        <div class="result-panel" aria-live="polite">
          <div>
            <div class="score-row">
              <div>
                <div style="font-size:12px;color:var(--color-text-muted);margin-bottom:4px">Calculated Risk Score</div>
                <div class="score-num" id="calcScore">12</div>
              </div>
              <span class="sev-pill sev-Medium" id="calcBand">Medium</span>
            </div>
            <div class="result-formula" id="calcFormula">Likelihood (3) × Impact (4) = 12 / 25</div>
            <div class="meter-track"><div class="meter-fill fill-Medium" id="calcMeter" style="width:48%"></div></div>
            <p id="calcExplain" style="margin:0;font-size:13.5px;color:var(--color-text-secondary)"></p>
          </div>
          <div style="margin-top:14px;padding-top:10px;border-top:1px solid var(--color-grid);font-size:12px;color:var(--color-text-muted)">
            Thresholds from <code>kpis.py</code>: Low 1–6 · Medium 8–12 · High 15–25
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- 3. Interactive 5x5 heatmap + severity distribution -->
  <section id="heatmap">
    <div class="wrap">
      <div class="sec-head">
        <h2>3. Interactive 5×5 Risk Heatmap &amp; Severity Distribution</h2>
        <p>All 25 likelihood × impact combinations classified by <code>kpis.risk_band()</code>. Select any cell to inspect its score, severity, and synchronize the calculator.</p>
      </div>
      <div class="card heat-wrap">
        <div>
          <div class="heat-grid" id="matrixGrid" role="grid" aria-label="5 by 5 risk severity matrix"></div>
          <div class="heat-axes-note"><span>Likelihood (1–5) →</span><span>↑ Impact (1–5)</span></div>
          <div class="legend">
            <span class="legend-item"><span class="swatch" style="background:var(--color-success-bg);border-color:var(--color-success)"></span> Low (1–6): __LOW_COUNT__/25 cells</span>
            <span class="legend-item"><span class="swatch" style="background:var(--color-warning-bg);border-color:var(--color-warning)"></span> Medium (8–12): __MED_COUNT__/25 cells</span>
            <span class="legend-item"><span class="swatch" style="background:var(--color-critical-bg);border-color:var(--color-critical)"></span> High (15–25): __HIGH_COUNT__/25 cells</span>
          </div>
        </div>
        <div>
          <h3 style="margin:0 0 8px">Selected Matrix Cell</h3>
          <div id="cellDetail" class="card" style="background:var(--color-background);margin-bottom:14px"></div>
          <h3 style="margin:0 0 4px">Matrix Severity Distribution</h3>
          <p style="margin:0;font-size:12.5px;color:var(--color-text-muted)">Share of the 25 scoring combinations in each band:</p>
          <div class="dist-bar" aria-label="Severity distribution across 25 matrix cells">
            <div class="dist-seg" style="width:__LOW_PCT__%;background:var(--color-success-bg);color:var(--color-success)">Low (__LOW_COUNT__)</div>
            <div class="dist-seg" style="width:__MED_PCT__%;background:var(--color-warning-bg);color:var(--color-warning-ink)">Med (__MED_COUNT__)</div>
            <div class="dist-seg" style="width:__HIGH_PCT__%;background:var(--color-critical-bg);color:var(--color-critical)">High (__HIGH_COUNT__)</div>
          </div>
          <p style="margin:8px 0 0;font-size:12.5px;color:var(--color-text-secondary)">
            <strong>How to interpret:</strong> Risks clustered in the upper-right (scores 15–25) represent severe, likely threats requiring executive sponsorship. Risks in the lower-left (1–6) can be monitored with routine controls.
          </p>
        </div>
      </div>
    </div>
  </section>

  <!-- 4. Inherent vs Residual Risk -->
  <section id="inherent-residual">
    <div class="wrap">
      <div class="sec-head">
        <h2>4. Inherent vs. Residual Risk <span class="sample-badge">Illustrative Sample Scenarios</span></h2>
        <p><strong>Inherent risk</strong> measures exposure before controls; <strong>residual risk</strong> measures what remains after treatment. The RiskOps dashboard leads with residual risk so leadership focuses on remaining exposure.</p>
      </div>
      <div class="grid-2">
        <div class="card">
          <h3>Credential Stuffing on Customer Portal</h3>
          <p><strong>Applied mitigation:</strong> MFA rollout &amp; conditional access policies (ISO 27001 A.5.17).</p>
          <div class="cmp-row">
            <div class="cmp-label"><span>Inherent Risk (L4 × I4)</span><strong>16 · High</strong></div>
            <div class="cmp-track"><div class="cmp-fill fill-High" style="width:64%"></div></div>
          </div>
          <div class="cmp-row">
            <div class="cmp-label"><span>Residual Risk (L2 × I3)</span><strong>6 · Low</strong></div>
            <div class="cmp-track"><div class="cmp-fill fill-Low" style="width:24%"></div></div>
          </div>
          <span class="reduction-pill">62.5% reduction in risk score (16 → 6)</span>
        </div>
        <div class="card">
          <h3>Ransomware via Endpoint Compromise</h3>
          <p><strong>Applied mitigation:</strong> EDR deployment, attack surface reduction, and immutable backups (A.8.7 / A.8.13).</p>
          <div class="cmp-row">
            <div class="cmp-label"><span>Inherent Risk (L4 × I5)</span><strong>20 · High</strong></div>
            <div class="cmp-track"><div class="cmp-fill fill-High" style="width:80%"></div></div>
          </div>
          <div class="cmp-row">
            <div class="cmp-label"><span>Residual Risk (L2 × I4)</span><strong>8 · Medium</strong></div>
            <div class="cmp-track"><div class="cmp-fill fill-Medium" style="width:32%"></div></div>
          </div>
          <span class="reduction-pill">60.0% reduction in risk score (20 → 8)</span>
        </div>
      </div>
    </div>
  </section>

  <!-- 5. Risk Treatment Lifecycle -->
  <section id="treatment">
    <div class="wrap">
      <div class="sec-head">
        <h2>5. Risk Treatment Lifecycle</h2>
        <p>Once a risk is scored, the risk owner selects one of four standard treatments and verifies the resulting residual score.</p>
      </div>
      <div class="flow" aria-label="Risk treatment lifecycle steps">
        <div class="flow-node">1. Identify<small>Asset, threat, owner</small></div>
        <div class="flow-node">2. Assess<small>Inherent L × I score</small></div>
        <div class="flow-node">3. Select Strategy<small>Avoid / Mitigate / Transfer / Accept</small></div>
        <div class="flow-node">4. Apply Control<small>Technical or contractual</small></div>
        <div class="flow-node">5. Re-evaluate<small>Verify residual score &amp; review date</small></div>
      </div>
      <div class="grid-4">
        <div class="card"><h3>Avoid</h3><p>Eliminate the risk by stopping the risky activity. <em>Example:</em> Decommissioning an unmaintained legacy FTP server instead of patching around it.</p></div>
        <div class="card"><h3>Mitigate</h3><p>Reduce likelihood or impact through controls. <em>Example:</em> Enforcing full-disk encryption via MDM and secret scanning in CI pipelines.</p></div>
        <div class="card"><h3>Transfer</h3><p>Shift financial or operational exposure to a third party. <em>Example:</em> Cyber insurance coverage and contractual vendor liability clauses.</p></div>
        <div class="card"><h3>Accept</h3><p>Retain low/bounded residual risk with formal owner sign-off. <em>Example:</em> Accepting a Low-band risk (score 4) with an annual review schedule.</p></div>
      </div>
    </div>
  </section>

  <!-- 6. KPI Methodology -->
  <section id="kpi-methodology">
    <div class="wrap">
      <div class="sec-head">
        <h2>6. KPI Methodology <span class="sample-badge">From kpis.py &amp; build_dashboard.py</span></h2>
        <p>Exact formulas, program targets, and sample calculations powering the executive and operational views.</p>
      </div>
      <div class="grid-2">
        <div class="card">
          <h3>SLA Compliance</h3>
          <p>Percentage of resolved findings closed on or before their severity due date (Critical __SLA_C__d, High __SLA_H__d, Medium __SLA_M__d) over a 3-month rolling window.</p>
          <div class="formula">closed_on_time = closed.notna() &amp; (closed &le; due)<br>SLA % = round(100 * mean(closed_on_time), 1)</div>
          <p><strong>Sample calculation:</strong> 90 on-time closures out of 100 resolved findings = <strong>90.0%</strong> (On target).</p>
          <div class="kpi-meta">Target: <strong>__T_SLA__</strong> · Amber tolerance: &ge; __A_SLA__%</div>
        </div>
        <div class="card">
          <h3>Mean Time to Remediate (MTTR)</h3>
          <p>Average calendar days from finding <code>opened</code> to <code>closed</code> per severity over a 3-month rolling window.</p>
          <div class="formula">mttr = (closed - opened).dt.days<br>MTTR = round(mean(mttr), 1)</div>
          <p><strong>Sample calculation:</strong> High findings closed in 14, 20, and 26 days → <strong>20.0 days</strong> (On target).</p>
          <div class="kpi-meta">High-severity target: <strong>__T_MTTR__</strong> · Amber tolerance: &le; __A_MTTR__ days</div>
        </div>
        <div class="card">
          <h3>Phishing Click Rate (and Report Rate)</h3>
          <p>Share of simulated campaign recipients who clicked the test link versus reported the suspicious email.</p>
          <div class="formula">click_rate = round(100 * clicked / sent, 1)<br>report_rate = round(100 * reported / sent, 1)</div>
          <p><strong>Sample calculation:</strong> 16 clicks out of 200 sent emails = <strong>8.0%</strong> click rate (On target).</p>
          <div class="kpi-meta">Click target: <strong>__T_PHISH__</strong> · Amber tolerance: &le; __A_PHISH__%</div>
        </div>
        <div class="card">
          <h3>Patch Latency</h3>
          <p>Median days between <code>patch_released</code> and <code>patch_applied</code> over the last 3 months (overall and per asset class).</p>
          <div class="formula">latency = (patch_applied - patch_released).dt.days<br>Patch Latency = median(latency)</div>
          <p><strong>Sample calculation:</strong> Latencies [5, 8, 10, 14, 31] days → median <strong>10 days</strong> (On target).</p>
          <div class="kpi-meta">Target: <strong>__T_PATCH__</strong> · Amber tolerance: &le; __A_PATCH__ days · Aging buckets: __BUCKETS__</div>
        </div>
      </div>
    </div>
  </section>
</main>

<footer>
  <div class="wrap footer-row">
    <span>RiskOps · Risk Methodology aligned to ISO 27005 &amp; NIST SP 800-30 · Rules sourced from <code>kpis.py</code></span>
    <div>
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html">Documentation</a>
    </div>
  </div>
</footer>

<script>
const MODEL = __MODEL_JSON__;

/* Theme toggle */
const root = document.documentElement;
document.getElementById('themeBtn').addEventListener('click', () => {
  const dark = getComputedStyle(root).colorScheme.includes('dark');
  root.dataset.theme = dark ? 'light' : 'dark';
});

let curLik = 3;
let curImp = 4;

function buildScaleButtons(containerId, labels, onSelect) {
  const el = document.getElementById(containerId);
  for (let v = 1; v <= 5; v++) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'scale-btn';
    btn.dataset.val = String(v);
    btn.innerHTML = v + '<small>' + labels[v][0] + '</small>';
    btn.addEventListener('click', () => onSelect(v));
    el.appendChild(btn);
  }
}

function buildHeatmap() {
  const grid = document.getElementById('matrixGrid');
  for (let im = 5; im >= 1; im--) {
    const ax = document.createElement('div');
    ax.className = 'h-axis';
    ax.textContent = String(im);
    grid.appendChild(ax);
    for (let li = 1; li <= 5; li++) {
      const score = li * im;
      const band = MODEL.bandByScore[score];
      const cell = document.createElement('button');
      cell.type = 'button';
      cell.className = 'h-cell band-' + band;
      cell.dataset.lik = String(li);
      cell.dataset.imp = String(im);
      cell.setAttribute('aria-label', `Likelihood ${li}, Impact ${im}, Score ${score}, ${band}`);
      cell.innerHTML = score + '<small>' + band + '</small>';
      cell.addEventListener('click', () => { curLik = li; curImp = im; syncUI(); });
      grid.appendChild(cell);
    }
  }
  const corner = document.createElement('div');
  corner.className = 'h-axis';
  grid.appendChild(corner);
  for (let li = 1; li <= 5; li++) {
    const ax = document.createElement('div');
    ax.className = 'h-axis';
    ax.textContent = String(li);
    grid.appendChild(ax);
  }
}

function syncUI() {
  const score = curLik * curImp;
  const band = MODEL.bandByScore[score];
  const likInfo = MODEL.likelihoodLabels[curLik];
  const impInfo = MODEL.impactLabels[curImp];

  document.getElementById('likLabel').textContent = curLik + ' · ' + likInfo[0];
  document.getElementById('impLabel').textContent = curImp + ' · ' + impInfo[0];
  document.querySelectorAll('#likBtns .scale-btn').forEach(b => b.classList.toggle('active', Number(b.dataset.val) === curLik));
  document.querySelectorAll('#impBtns .scale-btn').forEach(b => b.classList.toggle('active', Number(b.dataset.val) === curImp));

  document.getElementById('calcScore').textContent = String(score);
  const badge = document.getElementById('calcBand');
  badge.textContent = band;
  badge.className = 'sev-pill sev-' + band;
  document.getElementById('calcFormula').textContent = `Likelihood (${curLik}) × Impact (${curImp}) = ${score} / 25`;
  const meter = document.getElementById('calcMeter');
  meter.style.width = Math.round((score / 25) * 100) + '%';
  meter.className = 'meter-fill fill-' + band;
  document.getElementById('calcExplain').textContent =
    `${likInfo[0]} (${likInfo[1]}) × ${impInfo[0]} (${impInfo[1]}). ${MODEL.bandGuidance[band]}`;

  document.querySelectorAll('#matrixGrid .h-cell').forEach(c => {
    const sel = Number(c.dataset.lik) === curLik && Number(c.dataset.imp) === curImp;
    c.classList.toggle('selected', sel);
    c.setAttribute('aria-pressed', String(sel));
  });

  document.getElementById('cellDetail').innerHTML =
    `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">` +
    `<strong>Likelihood ${curLik} × Impact ${curImp} = ${score}</strong>` +
    `<span class="sev-pill sev-${band}">${band}</span></div>` +
    `<p style="margin:0;font-size:13px;color:var(--color-text-secondary)">${MODEL.bandGuidance[band]}</p>`;
}

buildScaleButtons('likBtns', MODEL.likelihoodLabels, v => { curLik = v; syncUI(); });
buildScaleButtons('impBtns', MODEL.impactLabels, v => { curImp = v; syncUI(); });
buildHeatmap();
syncUI();
</script>
</body>
</html>
"""


def build():
    model = build_matrix_model()
    c = model["counts"]
    html = (
        HTML_TEMPLATE
        .replace("__MODEL_JSON__", json.dumps(model))
        .replace("__LOW_COUNT__", str(c["Low"]))
        .replace("__MED_COUNT__", str(c["Medium"]))
        .replace("__HIGH_COUNT__", str(c["High"]))
        .replace("__LOW_PCT__", str(round(100 * c["Low"] / 25)))
        .replace("__MED_PCT__", str(round(100 * c["Medium"] / 25)))
        .replace("__HIGH_PCT__", str(round(100 * c["High"] / 25)))
        .replace("__SLA_C__", str(SLA_DAYS["Critical"]))
        .replace("__SLA_H__", str(SLA_DAYS["High"]))
        .replace("__SLA_M__", str(SLA_DAYS["Medium"]))
        .replace("__T_SLA__", TARGETS["sla_pct"]["label"])
        .replace("__A_SLA__", str(TARGETS["sla_pct"]["amber"]))
        .replace("__T_MTTR__", TARGETS["mttr_high"]["label"])
        .replace("__A_MTTR__", str(TARGETS["mttr_high"]["amber"]))
        .replace("__T_PHISH__", TARGETS["phish_click"]["label"])
        .replace("__A_PHISH__", str(TARGETS["phish_click"]["amber"]))
        .replace("__T_PATCH__", TARGETS["patch_latency"]["label"])
        .replace("__A_PATCH__", str(TARGETS["patch_latency"]["amber"]))
        .replace("__BUCKETS__", ", ".join(AGE_BUCKETS))
    )
    (DIST / "methodology.html").write_text(html)
    (DOCS / "methodology.html").write_text(html)
    print(f"dist/methodology.html written ({len(html) // 1024} KB)")
    print(f"docs/methodology.html written ({len(html) // 1024} KB)")


if __name__ == "__main__":
    build()

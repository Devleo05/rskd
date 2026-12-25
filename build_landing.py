#!/usr/bin/env python3
"""Render the visual-first rskd Home page (dist/index.html and docs/index.html).

Reads live headline KPIs and the 5x5 residual risk heatmap from data/*.csv and kpis.py,
and replaces text-heavy blocks with crisp inline SVG micro-graphics and scannable subsections.
"""
from datetime import date
from pathlib import Path
import shutil

import pandas as pd

from kpis import TARGETS, tile_status
from site_icons import icon
from site_nav import (
    ISSUES_URL,
    PRE_PAINT_THEME_SCRIPT,
    REPO_URL,
    render_theme_toggle_js,
    render_topbar,
)
from site_theme import FONT_LINKS_HTML, SHARED_THEME_CSS

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DOCS = ROOT / "docs"
DIST.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

TODAY = date(2026, 11, 8)

DEVELOPER_PROFILE = {
    "name": "Devleo05",
    "github_url": "https://github.com/Devleo05",
}


def load_preview_metrics():
    """Compute real headline KPIs and 5x5 residual heatmap from data/*.csv."""
    risks = pd.read_csv(ROOT / "data/risks.csv")
    findings = pd.read_csv(ROOT / "data/findings.csv", parse_dates=["opened", "due", "closed"])
    phishing = pd.read_csv(ROOT / "data/phishing.csv", parse_dates=["campaign_date"])
    patching = pd.read_csv(ROOT / "data/patching.csv", parse_dates=["patch_released", "patch_applied"])

    findings["month"] = findings["opened"].dt.to_period("M")
    findings["closed_on_time"] = findings["closed"].notna() & (findings["closed"] <= findings["due"])
    findings["resolved"] = findings["closed"].notna()
    findings["mttr"] = (findings["closed"] - findings["opened"]).dt.days

    months = sorted(findings["month"].unique())
    last3 = months[-3:]
    res_last = findings[findings["month"].isin(last3) & findings["resolved"]]

    sla_now = round(100 * res_last["closed_on_time"].mean(), 1)
    mttr_high_now = round(res_last[res_last["severity"] == "High"]["mttr"].mean(), 1)

    phishing["click_rate"] = round(100 * phishing["clicked"] / phishing["sent"], 1)
    click_now = float(phishing["click_rate"].iloc[-1])

    patching["latency"] = (patching["patch_applied"] - patching["patch_released"]).dt.days
    patching["month"] = patching["patch_released"].dt.to_period("M")
    plat_now = int(patching[patching["month"].isin(last3)]["latency"].median())

    heat = [[0] * 5 for _ in range(5)]
    for _, r in risks.iterrows():
        li, im = int(r["residual_likelihood"]), int(r["residual_impact"])
        heat[im - 1][li - 1] += 1

    return {
        "n_risks": len(risks),
        "n_findings": len(findings),
        "n_campaigns": len(phishing),
        "n_patches": len(patching),
        "high_risks": int((risks["residual_score"] >= 15).sum()),
        "sla_now": sla_now,
        "mttr_high_now": mttr_high_now,
        "click_now": click_now,
        "plat_now": plat_now,
        "heat": heat,
    }


def render_mini_heatmap(heat):
    """Render a static 5x5 residual heatmap grid using CSS level classes."""
    maxc = max(max(row) for row in heat) or 1
    cells = []
    for im in range(4, -1, -1):
        cells.append(f'<div class="m-axis" aria-hidden="true">{im + 1}</div>')
        for li in range(5):
            c = heat[im][li]
            lvl = 0 if c == 0 else min(6, max(1, round((c / maxc) * 6)))
            cells.append(
                f'<div class="m-cell lvl-{lvl}" title="Likelihood {li + 1} × Impact {im + 1}: {c} risks">{c}</div>'
            )
    cells.append('<div class="m-axis" aria-hidden="true"></div>')
    for li in range(1, 6):
        cells.append(f'<div class="m-axis" aria-hidden="true">{li}</div>')
    return "".join(cells)


def render_preview_tiles(m):
    """Render the 4 real KPI tiles inside the hero product preview."""
    items = [
        ("SLA Compliance", f"{m['sla_now']:.0f}%", tile_status("sla_pct", m["sla_now"]), TARGETS["sla_pct"]["label"]),
        ("MTTR (High)", f"{m['mttr_high_now']:.0f}d", tile_status("mttr_high", m["mttr_high_now"]), TARGETS["mttr_high"]["label"]),
        ("Phishing Click", f"{m['click_now']:.0f}%", tile_status("phish_click", m["click_now"]), TARGETS["phish_click"]["label"]),
        ("Patch Latency", f"{m['plat_now']}d", tile_status("patch_latency", m["plat_now"]), TARGETS["patch_latency"]["label"]),
    ]
    status_label = {"good": "On target", "warn": "Attention", "bad": "Off target"}
    return "".join(
        f'<div class="p-tile">'
        f'<span class="p-label">{label}</span>'
        f'<strong class="p-val">{val}</strong>'
        f'<span class="p-meta st-{st}">{status_label[st]} · {tgt}</span>'
        f'</div>'
        for label, val, st, tgt in items
    )


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>rskd – Cybersecurity Risk Intelligence</title>
<meta name="description" content="Identify risks, quantify threats, and monitor security KPIs with rskd — a transparent, file-based cybersecurity risk register and KPI intelligence platform.">
__FONT_LINKS__
__PRE_PAINT__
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

  --color-critical: #913c23;
  --color-high: #92623c;
  --color-warning: #f59e0b;
  --color-success: #4f6d2c;

  --color-heat-0: #e9e6da;
  --color-heat-1: #eae5f3;
  --color-heat-2: #d6c8f0;
  --color-heat-3: #bca5ec;
  --color-heat-4: #8b68c0;
  --color-heat-5: #7755ab;
  --color-heat-6: #594082;
  --color-heat-ink-light: #20221f;
  --color-heat-ink-dark: #fffef8;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --color-background: #0d0f12;
    --color-surface: #1b1d1a;
    --color-surface-elevated: #262924;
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
    --color-text-muted: #9ea690;

    --color-border: rgba(245, 243, 235, 0.12);
    --color-border-strong: #c0f75b;
    --color-grid: #343832;

    --color-critical: #f87171;
    --color-high: #f0b493;
    --color-warning: #f59e0b;
    --color-success: #c0f75b;

    --color-heat-0: #2b2e29;
    --color-heat-1: #322944;
    --color-heat-2: #463566;
    --color-heat-3: #594082;
    --color-heat-4: #7755ab;
    --color-heat-5: #8b68c0;
    --color-heat-6: #ae99e7;
    --color-heat-ink-light: #20221f;
    --color-heat-ink-dark: #f5f3eb;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --color-background: #0d0f12;
  --color-surface: #1b1d1a;
  --color-surface-elevated: #262924;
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
  --color-text-muted: #9ea690;

  --color-border: rgba(245, 243, 235, 0.12);
  --color-border-strong: #c0f75b;
  --color-grid: #343832;

  --color-critical: #f87171;
  --color-high: #f0b493;
  --color-warning: #f59e0b;
  --color-success: #c0f75b;

  --color-heat-0: #2b2e29;
  --color-heat-1: #322944;
  --color-heat-2: #463566;
  --color-heat-3: #594082;
  --color-heat-4: #7755ab;
  --color-heat-5: #8b68c0;
  --color-heat-6: #ae99e7;
  --color-heat-ink-light: #20221f;
  --color-heat-ink-dark: #f5f3eb;
}

* { box-sizing: border-box; }
::selection { background: var(--color-primary-soft); color: var(--color-on-secondary); }
body {
  margin: 0;
  background: var(--color-background);
  color: var(--color-text-primary);
  font: 14.5px/1.6 var(--font-sans);
}
a { color: inherit; }
a:focus-visible, button:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 0 20px; }

/* Buttons */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  padding: 9px 16px; border-radius: 8px; font-size: 13.5px; font-weight: 600;
  text-decoration: none; border: 1px solid var(--color-border); cursor: pointer;
}
.btn-primary { background: var(--color-secondary); color: var(--color-on-secondary); border-color: var(--color-border-strong); }
.btn-primary:hover { background: var(--color-secondary-hover); }
.btn-secondary { background: var(--color-surface); color: var(--color-text-primary); }
.btn-secondary:hover { background: var(--color-accent-tint); border-color: var(--color-primary); color: var(--color-primary); }

/* 1. Hero */
.hero { padding: 44px 0 40px; border-bottom: 1px solid var(--color-border); }
.hero-grid { display: grid; grid-template-columns: minmax(0, 1.02fr) minmax(0, 0.98fr); gap: 32px; align-items: center; }
.hero-grid > * { min-width: 0; }
.eyebrow {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
  background: var(--color-accent-tint); color: var(--color-primary); border: 1px solid var(--color-border);
  font-size: 12px; font-weight: 600; margin-bottom: 12px;
}
.hero h1 { font-size: clamp(28px, 3.4vw, 40px); line-height: 1.14; margin: 0 0 8px; }
.tagline { font-size: 16px; font-weight: 600; color: var(--color-primary); margin: 0 0 12px; }
.hero-desc { color: var(--color-text-secondary); font-size: 14.5px; max-width: 480px; margin: 0 0 20px; }
.hero-cta { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 18px; }
.stat-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.stat-chip {
  padding: 4px 10px; border-radius: 8px; background: var(--color-surface);
  border: 1px solid var(--color-border); font-size: 12px; color: var(--color-text-muted);
}
.stat-chip strong { color: var(--color-text-primary); font-family: var(--font-mono); }

/* Hero Preview Card */
.preview-card { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 10px; overflow: hidden; }
.preview-bar {
  display: flex; align-items: center; justify-content: space-between;
  padding: 9px 14px; background: var(--color-surface-elevated);
  border-bottom: 1px solid var(--color-border); font-size: 12px; color: var(--color-text-secondary); font-weight: 600;
}
.preview-dots { display: inline-flex; gap: 5px; }
.preview-dots span { width: 8px; height: 8px; border-radius: 50%; background: var(--color-grid); }
.preview-body { padding: 14px; }
.p-tiles { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 12px; }
.p-tile {
  background: var(--color-background); border: 1px solid var(--color-border);
  border-radius: 8px; padding: 8px 10px; display: flex; flex-direction: column; gap: 2px;
}
.p-label { font-size: 11px; color: var(--color-text-muted); }
.p-val { font-size: 19px; line-height: 1.2; }
.p-meta { font-size: 10.5px; font-weight: 600; }
.p-meta.st-good { color: var(--color-success); }
.p-meta.st-warn { color: var(--color-high); }
.p-meta.st-bad { color: var(--color-critical); }
.preview-heat-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px; font-size: 12px; }
.preview-heat-head small { font-size: 11px; color: var(--color-text-muted); }
.m-heat { display: grid; grid-template-columns: 16px repeat(5, 1fr); gap: 3px; }
.m-axis { display: flex; align-items: center; justify-content: center; font-size: 10px; color: var(--color-text-muted); }
.m-cell {
  aspect-ratio: 2.1; border-radius: 4px; display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 600;
}
.lvl-0 { background: var(--color-heat-0); color: var(--color-text-muted); }
.lvl-1 { background: var(--color-heat-1); color: var(--color-heat-ink-light); }
.lvl-2 { background: var(--color-heat-2); color: var(--color-heat-ink-light); }
.lvl-3 { background: var(--color-heat-3); color: var(--color-heat-ink-light); }
.lvl-4 { background: var(--color-heat-4); color: var(--color-heat-ink-dark); }
.lvl-5 { background: var(--color-heat-5); color: var(--color-heat-ink-dark); }
.lvl-6 { background: var(--color-heat-6); color: var(--color-heat-ink-dark); }
:root[data-theme="dark"] .lvl-1, :root[data-theme="dark"] .lvl-2, :root[data-theme="dark"] .lvl-3 { color: var(--color-heat-ink-dark); }
:root[data-theme="dark"] .lvl-6 { color: var(--color-heat-ink-light); }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .lvl-1,
  :root:not([data-theme="light"]) .lvl-2,
  :root:not([data-theme="light"]) .lvl-3 { color: var(--color-heat-ink-dark); }
  :root:not([data-theme="light"]) .lvl-6 { color: var(--color-heat-ink-light); }
}
.preview-foot {
  display: flex; justify-content: space-between; align-items: center; padding: 9px 14px;
  border-top: 1px solid var(--color-border); background: var(--color-surface-elevated); font-size: 12px; color: var(--color-text-muted);
}
.preview-foot a { color: var(--color-primary); font-weight: 600; text-decoration: none; }
.preview-foot a:hover { text-decoration: underline; }

/* Sections */
section { padding: 36px 0; border-bottom: 1px solid var(--color-border); }
.sec-row { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; margin-bottom: 18px; }
.sec-row h2 { font-size: 20px; margin: 0; }
.sec-row span { font-size: 13px; color: var(--color-text-muted); }

/* 2. Visual Capabilities Bento */
.bento { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.b-card {
  background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 10px;
  padding: 16px; display: flex; flex-direction: column; gap: 10px; min-width: 0;
}
.b-visual {
  height: 58px; border-radius: 8px; background: var(--color-background);
  border: 1px solid var(--color-border); display: flex; align-items: center; justify-content: center;
  padding: 6px 10px; overflow: hidden;
}
.b-visual svg { width: 100%; height: 100%; display: block; }
.b-card h3 { font-size: 14.5px; margin: 0; display: flex; align-items: center; gap: 7px; }
.b-card p { margin: 0; font-size: 13px; color: var(--color-text-secondary); }

/* 3. Pipeline Graphic */
.pipe-card {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 18px; overflow-x: auto;
}
.pipe-card svg { width: 100%; min-width: 680px; height: auto; display: block; }

/* 4. Standards & Stack Strip */
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.card { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 10px; padding: 18px; min-width: 0; }
.card h3 { font-size: 14.5px; margin: 0 0 10px; display: flex; align-items: center; gap: 7px; }
.pill-row { display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 10px; }
.pill {
  font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 999px;
  background: var(--color-background); border: 1px solid var(--color-border); color: var(--color-text-primary);
}
.pill-accent { background: var(--color-accent-tint); color: var(--color-primary); }
.mini-note { margin: 0; font-size: 12.5px; color: var(--color-text-muted); }
.cmd-chip {
  display: inline-flex; align-items: center; flex-wrap: wrap; gap: 6px 8px; margin-top: 4px; max-width: 100%;
  padding: 5px 10px; border-radius: 6px; background: var(--color-background);
  border: 1px solid var(--color-border); font-family: var(--font-mono); font-size: 12px; color: var(--color-text-primary);
}

/* 5. Explore Hub */
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.hub-card {
  display: flex; flex-direction: column; gap: 6px; text-decoration: none;
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 16px 18px; transition: border-color 0.15s ease;
}
.hub-card:hover { border-color: var(--color-primary); }
.hub-card h3 { font-size: 15px; margin: 0; display: flex; align-items: center; justify-content: space-between; color: var(--color-text-primary); }
.hub-card p { margin: 0; font-size: 13px; color: var(--color-text-secondary); }
.hub-link { font-size: 12.5px; font-weight: 600; color: var(--color-primary); margin-top: 4px; }

/* Footer */
footer { padding: 26px 0 38px; color: var(--color-text-muted); font-size: 12.5px; }
.footer-grid { display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }
.footer-links { display: flex; gap: 16px; flex-wrap: wrap; }
.footer-links a { text-decoration: none; color: var(--color-text-secondary); }
.footer-links a:hover { color: var(--color-primary); }

@media (max-width: 960px) {
  .hero-grid, .grid-2 { grid-template-columns: minmax(0, 1fr); }
  .bento, .grid-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 620px) {
  .wrap { padding: 0 14px; }
  .hero { padding: 28px 0; }
  .bento, .grid-3 { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 400px) {
  .p-tiles { grid-template-columns: 1fr; }
}
__SHARED_THEME_CSS__
</style>
</head>
<body>

__TOPBAR__

<main id="top">
  <!-- 1. Hero -->
  <header class="hero">
    <div class="wrap hero-grid">
      <div>
        <span class="eyebrow">__IC_SHIELD__ Cybersecurity GRC · Risk &amp; KPI Intelligence</span>
        <h1>rskd – Cybersecurity Risk Intelligence</h1>
        <p class="tagline">Identify risks. Quantify threats. Strengthen security.</p>
        <p class="hero-desc">
          Turn plain CSV security data into an interactive 5×5 risk register, rolling KPI dashboard,
          and hands-on learning suite — zero backend required.
        </p>
        <div class="hero-cta">
          <a class="btn btn-primary" href="./dashboard.html">__IC_DASH__ Explore Dashboard __IC_ARROW__</a>
          <a class="btn btn-secondary" href="./docs.html">__IC_BOOK__ Open Docs</a>
        </div>
        <div class="stat-chips">
          <span class="stat-chip"><strong>__N_RISKS__</strong> risks</span>
          <span class="stat-chip"><strong>__N_FINDINGS__</strong> findings</span>
          <span class="stat-chip"><strong>__N_CAMPAIGNS__</strong> phishing runs</span>
          <span class="stat-chip"><strong>__HIGH_RISKS__</strong> high residual</span>
        </div>
      </div>

      <aside class="preview-card" aria-label="Live dashboard preview">
        <div class="preview-bar">
          <span class="preview-dots" aria-hidden="true"><span></span><span></span><span></span></span>
          <span>Live Data Preview · __TODAY__</span>
        </div>
        <div class="preview-body">
          <div class="p-tiles">__PREVIEW_TILES__</div>
          <div class="preview-heat-head">
            <span><strong>Residual risk heatmap (5×5)</strong></span>
            <small>Likelihood × Impact</small>
          </div>
          <div class="m-heat" role="img" aria-label="5 by 5 residual risk heatmap">__MINI_HEATMAP__</div>
        </div>
        <div class="preview-foot">
          <span>Computed from <code>data/*.csv</code></span>
          <a href="./dashboard.html">Full dashboard →</a>
        </div>
      </aside>
    </div>
  </header>

  <!-- 2. Visual Capabilities Bento -->
  <section id="capabilities">
    <div class="wrap">
      <div class="sec-row">
        <h2>Core Capabilities</h2>
        <span>Every visual below is computed live from repository CSVs</span>
      </div>
      <div class="bento">
        <div class="b-card">
          <div class="b-visual" aria-hidden="true">
            <svg viewBox="0 0 220 44">
              <rect x="4" y="10" width="58" height="24" rx="5" fill="var(--color-accent-tint)" stroke="var(--color-primary)" stroke-width="1"/>
              <text x="33" y="26" text-anchor="middle" font-size="10" font-family="var(--font-mono)" fill="var(--color-primary)">A.5.17</text>
              <rect x="70" y="10" width="58" height="24" rx="5" fill="var(--color-accent-tint)" stroke="var(--color-primary)" stroke-width="1"/>
              <text x="99" y="26" text-anchor="middle" font-size="10" font-family="var(--font-mono)" fill="var(--color-primary)">A.8.8</text>
              <rect x="136" y="10" width="76" height="24" rx="5" fill="var(--color-surface-elevated)" stroke="var(--color-border)" stroke-width="1"/>
              <text x="174" y="26" text-anchor="middle" font-size="10" font-family="var(--font-mono)" fill="var(--color-text-secondary)">60 risks</text>
            </svg>
          </div>
          <h3>__IC_SHIELD__ Risk Register</h3>
          <p>60 inherent &amp; residual risks mapped to ISO 27001 Annex A controls.</p>
        </div>

        <div class="b-card">
          <div class="b-visual" aria-hidden="true">
            <svg viewBox="0 0 220 44">
              <rect x="18" y="6" width="32" height="14" rx="3" fill="var(--color-heat-1)"/>
              <rect x="54" y="6" width="32" height="14" rx="3" fill="var(--color-heat-3)"/>
              <rect x="90" y="6" width="32" height="14" rx="3" fill="var(--color-heat-4)"/>
              <rect x="126" y="6" width="32" height="14" rx="3" fill="var(--color-heat-5)"/>
              <rect x="162" y="6" width="32" height="14" rx="3" fill="var(--color-heat-6)"/>
              <rect x="18" y="24" width="32" height="14" rx="3" fill="var(--color-heat-0)"/>
              <rect x="54" y="24" width="32" height="14" rx="3" fill="var(--color-heat-2)"/>
              <rect x="90" y="24" width="32" height="14" rx="3" fill="var(--color-heat-3)"/>
              <rect x="126" y="24" width="32" height="14" rx="3" fill="var(--color-heat-4)"/>
              <rect x="162" y="24" width="32" height="14" rx="3" fill="var(--color-heat-5)"/>
            </svg>
          </div>
          <h3>__IC_HEAT__ 5×5 Risk Heatmap</h3>
          <p>Interactive likelihood × impact matrix with per-cell risk tooltips.</p>
        </div>

        <div class="b-card">
          <div class="b-visual" aria-hidden="true">
            <svg viewBox="0 0 220 44">
              <line x1="10" y1="14" x2="210" y2="14" stroke="var(--color-grid)" stroke-dasharray="4 3" stroke-width="1"/>
              <polyline fill="none" stroke="var(--color-primary)" stroke-width="2.2" points="12,34 52,30 92,24 132,18 172,13 208,10"/>
              <polyline fill="none" stroke="var(--color-warning)" stroke-width="2" points="12,38 52,35 92,31 132,27 172,22 208,19"/>
            </svg>
          </div>
          <h3>__IC_CHECK__ SLA &amp; MTTR Trends</h3>
          <p>3-month rolling SLA compliance &amp; remediation speed by severity.</p>
        </div>

        <div class="b-card">
          <div class="b-visual" aria-hidden="true">
            <svg viewBox="0 0 220 44">
              <rect x="12" y="6" width="54" height="7" rx="3" fill="var(--color-primary)"/>
              <rect x="12" y="18" width="96" height="7" rx="3" fill="var(--color-primary)"/>
              <rect x="12" y="30" width="154" height="7" rx="3" fill="var(--color-primary-soft)"/>
              <line x1="114" y1="3" x2="114" y2="41" stroke="var(--color-text-muted)" stroke-dasharray="3 3" stroke-width="1"/>
            </svg>
          </div>
          <h3>__IC_WRENCH__ Patch Latency</h3>
          <p>Median days to deploy patches across 5 infrastructure asset classes.</p>
        </div>

        <div class="b-card">
          <div class="b-visual" aria-hidden="true">
            <svg viewBox="0 0 220 44">
              <polyline fill="none" stroke="var(--color-critical)" stroke-width="2.2" points="14,12 64,18 114,24 164,31 206,34"/>
              <polyline fill="none" stroke="var(--color-success)" stroke-width="2.2" points="14,34 64,29 114,22 164,15 206,10"/>
            </svg>
          </div>
          <h3>__IC_MAIL__ Phishing Metrics</h3>
          <p>Monthly click vs. report rates tracked against the &lt; 10% target.</p>
        </div>

        <div class="b-card">
          <div class="b-visual" aria-hidden="true">
            <svg viewBox="0 0 220 44">
              <rect x="8" y="12" width="62" height="20" rx="10" fill="var(--color-secondary)"/>
              <text x="39" y="25" text-anchor="middle" font-size="9.5" font-weight="700" fill="var(--color-on-secondary)">On target</text>
              <rect x="78" y="12" width="62" height="20" rx="10" fill="var(--color-surface-elevated)" stroke="var(--color-warning)" stroke-width="1"/>
              <text x="109" y="25" text-anchor="middle" font-size="9.5" font-weight="600" fill="var(--color-text-primary)">Attention</text>
              <rect x="148" y="12" width="64" height="20" rx="10" fill="var(--color-surface-elevated)" stroke="var(--color-critical)" stroke-width="1"/>
              <text x="180" y="25" text-anchor="middle" font-size="9.5" font-weight="600" fill="var(--color-critical)">Off target</text>
            </svg>
          </div>
          <h3>__IC_TARGET__ Executive KPIs</h3>
          <p>Auto-generated quarterly summary &amp; target status badges from live data.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- 3. Visual Pipeline -->
  <section id="workflow">
    <div class="wrap">
      <div class="sec-row">
        <h2>How It Works</h2>
        <span>Reproducible static pipeline — zero backend database</span>
      </div>
      <div class="pipe-card">
        <svg viewBox="0 0 920 116" role="img" aria-label="Pipeline: Security Data CSVs to Risk Processing in kpis.py to KPI Calculation in pandas to Self-contained HTML Dashboard">
          <defs>
            <marker id="pArr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--color-primary)" />
            </marker>
          </defs>
          <rect x="8" y="16" width="196" height="84" rx="10" fill="var(--color-background)" stroke="var(--color-border)" stroke-width="1.2"/>
          <text x="106" y="46" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">1. Security Data</text>
          <text x="106" y="66" text-anchor="middle" font-size="11" font-family="var(--font-mono)" fill="var(--color-primary)">data/*.csv</text>
          <text x="106" y="84" text-anchor="middle" font-size="10.5" fill="var(--color-text-muted)">Risks, findings, phishing, patches</text>

          <line x1="204" y1="58" x2="240" y2="58" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#pArr)"/>

          <rect x="244" y="16" width="196" height="84" rx="10" fill="var(--color-background)" stroke="var(--color-border)" stroke-width="1.2"/>
          <text x="342" y="46" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">2. Risk Processing</text>
          <text x="342" y="66" text-anchor="middle" font-size="11" font-family="var(--font-mono)" fill="var(--color-primary)">kpis.py</text>
          <text x="342" y="84" text-anchor="middle" font-size="10.5" fill="var(--color-text-muted)">5×5 bands, SLAs &amp; targets</text>

          <line x1="440" y1="58" x2="476" y2="58" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#pArr)"/>

          <rect x="480" y="16" width="196" height="84" rx="10" fill="var(--color-background)" stroke="var(--color-border)" stroke-width="1.2"/>
          <text x="578" y="46" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">3. KPI Calculation</text>
          <text x="578" y="66" text-anchor="middle" font-size="11" font-family="var(--font-mono)" fill="var(--color-primary)">pandas · build_*.py</text>
          <text x="578" y="84" text-anchor="middle" font-size="10.5" fill="var(--color-text-muted)">Rolling windows &amp; deltas</text>

          <line x1="676" y1="58" x2="712" y2="58" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#pArr)"/>

          <rect x="716" y="16" width="196" height="84" rx="10" fill="var(--color-accent-tint)" stroke="var(--color-primary)" stroke-width="1.4"/>
          <text x="814" y="46" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">4. HTML Dashboard</text>
          <text x="814" y="66" text-anchor="middle" font-size="11" font-family="var(--font-mono)" fill="var(--color-primary)">Chart.js 4.4.1</text>
          <text x="814" y="84" text-anchor="middle" font-size="10.5" fill="var(--color-text-secondary)">Offline &amp; GitHub Pages ready</text>
        </svg>
      </div>
    </div>
  </section>

  <!-- 4. Standards & Tech Stack Strip -->
  <section id="standards-stack">
    <div class="wrap grid-2">
      <div class="card">
        <h3>__IC_LOCK__ Framework Alignment</h3>
        <div class="pill-row">
          <span class="pill pill-accent">ISO/IEC 27001</span>
          <span class="pill pill-accent">ISO 27005</span>
          <span class="pill pill-accent">NIST Cybersecurity Framework</span>
          <span class="pill pill-accent">NIST SP 800-30</span>
          <span class="pill pill-accent">COBIT</span>
        </div>
        <p class="mini-note">
          Maps scoring scales and control references for structured reporting &amp; learning; does not claim formal certification.
        </p>
      </div>

      <div class="card">
        <h3>__IC_TERM__ Stack &amp; One-Command Run</h3>
        <div class="pill-row">
          <span class="pill">Python 3</span>
          <span class="pill">pandas &ge; 2.0</span>
          <span class="pill">Chart.js 4.4.1</span>
          <span class="pill">HTML5 / CSS3 / JS</span>
          <span class="pill">pytest</span>
          <span class="pill">GitHub Actions</span>
        </div>
        <div class="cmd-chip"><span>$ ./start.sh</span><span style="color:var(--color-text-muted)"># builds, tests &amp; serves locally</span></div>
      </div>
    </div>
  </section>

  <!-- 5. Explore Hub -->
  <section id="explore">
    <div class="wrap">
      <div class="sec-row">
        <h2>Explore the Platform</h2>
        <span>4 unified pages · persistent light &amp; dark themes</span>
      </div>
      <div class="grid-3">
        <a class="hub-card" href="./dashboard.html">
          <h3><span>__IC_DASH__ KPI Dashboard</span><span>→</span></h3>
          <p>Executive summary, 5×5 residual heatmap, 5 Chart.js trends, and full 60-risk register.</p>
          <span class="hub-link">Open Dashboard</span>
        </a>
        <a class="hub-card" href="./docs.html">
          <h3><span>__IC_BOOK__ Docs &amp; Methodology</span><span>→</span></h3>
          <p>10 GRC articles, interactive 5×5 Risk Calculator, and Technical Architecture diagrams.</p>
          <span class="hub-link">Open Docs</span>
        </a>
        <a class="hub-card" href="./playground.html">
          <h3><span>__IC_PLAY__ Cyber Playground</span><span>→</span></h3>
          <p>5 hands-on fictional exercises: risk triage, phishing, incidents, and RBAC.</p>
          <span class="hub-link">Start Exercises</span>
        </a>
      </div>
    </div>
  </section>
</main>

<footer>
  <div class="wrap footer-grid">
    <div>
      <strong style="color:var(--color-text-primary)">rskd</strong> · Maintained by
      <a href="__DEV_GITHUB__" target="_blank" rel="noopener noreferrer" style="color:var(--color-primary)">__DEV_NAME__</a> · Synthetic demo data
    </div>
    <div class="footer-links" aria-label="Footer navigation">
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html">Docs</a>
      <a href="./playground.html">Playground</a>
      <a href="__REPO_URL__" target="_blank" rel="noopener noreferrer">GitHub</a>
      <a href="__ISSUES_URL__" target="_blank" rel="noopener noreferrer">Issues</a>
    </div>
  </div>
</footer>

<script>
__THEME_TOGGLE_JS__
</script>
</body>
</html>
"""


def build():
    m = load_preview_metrics()
    dev = DEVELOPER_PROFILE
    html = (
        HTML_TEMPLATE
        .replace("__FONT_LINKS__", FONT_LINKS_HTML)
        .replace("__PRE_PAINT__", PRE_PAINT_THEME_SCRIPT)
        .replace("__SHARED_THEME_CSS__", SHARED_THEME_CSS)
        .replace("__TOPBAR__", render_topbar("./index.html"))
        .replace("__THEME_TOGGLE_JS__", render_theme_toggle_js())
        .replace("__IC_SHIELD__", icon("shield", 15))
        .replace("__IC_DASH__", icon("dashboard", 15))
        .replace("__IC_BOOK__", icon("book", 15))
        .replace("__IC_ARROW__", icon("arrow-right", 15))
        .replace("__IC_HEAT__", icon("heatmap", 15))
        .replace("__IC_TARGET__", icon("target", 15))
        .replace("__IC_CHECK__", icon("check", 15))
        .replace("__IC_WRENCH__", icon("wrench", 15))
        .replace("__IC_MAIL__", icon("mail", 15))
        .replace("__IC_LOCK__", icon("lock", 15))
        .replace("__IC_TERM__", icon("terminal", 15))
        .replace("__IC_PLAY__", icon("playground", 15))
        .replace("__N_RISKS__", str(m["n_risks"]))
        .replace("__N_FINDINGS__", str(m["n_findings"]))
        .replace("__N_CAMPAIGNS__", str(m["n_campaigns"]))
        .replace("__HIGH_RISKS__", str(m["high_risks"]))
        .replace("__PREVIEW_TILES__", render_preview_tiles(m))
        .replace("__MINI_HEATMAP__", render_mini_heatmap(m["heat"]))
        .replace("__REPO_URL__", REPO_URL)
        .replace("__ISSUES_URL__", ISSUES_URL)
        .replace("__DEV_NAME__", dev["name"])
        .replace("__DEV_GITHUB__", dev["github_url"])
        .replace("__TODAY__", TODAY.isoformat())
    )

    (DIST / "index.html").write_text(html)
    (DOCS / "index.html").write_text(html)

    dashboard_src = DIST / "dashboard.html"
    if dashboard_src.exists():
        shutil.copy2(dashboard_src, DOCS / "dashboard.html")

    print(f"dist/index.html written ({len(html) // 1024} KB)")
    print(f"docs/index.html written ({len(html) // 1024} KB)")
    if (DOCS / "dashboard.html").exists():
        print(f"docs/dashboard.html synced ({(DOCS / 'dashboard.html').stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build()

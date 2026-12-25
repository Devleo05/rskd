#!/usr/bin/env python3
"""Render the rskd cybersecurity product landing page (dist/index.html and docs/index.html).

Reads live summary metrics and the 5x5 residual risk heatmap from data/*.csv and kpis.py
so the product preview reflects real repository data rather than hardcoded values.
"""
from datetime import date
from pathlib import Path
import shutil

import pandas as pd

from kpis import SLA_DAYS, TARGETS, tile_status
from site_icons import icon
from site_nav import (
    ISSUES_URL,
    PRE_PAINT_THEME_SCRIPT,
    REPO_URL,
    render_nav_links,
    render_theme_button,
    render_theme_toggle_js,
)
from site_theme import AMBIENT_GRID_HTML, EDITORIAL_SURFACES_CSS, FONT_LINKS_HTML, SHARED_THEME_CSS

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DOCS = ROOT / "docs"
DIST.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

TODAY = date(2026, 11, 8)

# Configurable maintainer profile — customize directly here.
DEVELOPER_PROFILE = {
    "name": "Devleo05",
    "role": "Repository Maintainer (configurable in build_landing.py)",
    "github_url": "https://github.com/Devleo05",
    "bio": (
        "Customize DEVELOPER_PROFILE in build_landing.py to add your own "
        "background, focus areas, and contact links."
    ),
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
            if c == 0:
                lvl = 0
            else:
                lvl = min(6, max(1, round((c / maxc) * 6)))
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
    html = []
    for label, val, st, tgt in items:
        html.append(
            f'<div class="p-tile">'
            f'<span class="p-label">{label}</span>'
            f'<strong class="p-val">{val}</strong>'
            f'<span class="p-meta st-{st}">{status_label[st]} · {tgt}</span>'
            f'</div>'
        )
    return "".join(html)


HTML_TEMPLATE = """<!doctype html>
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
  /* Hackademy core surfaces & neutrals */
  --color-background: #f5f3eb;
  --color-surface: #fffef8;
  --color-surface-elevated: #e9e6da;
  --color-surface-hover: #ece9df;
  --color-accent-tint: #eae5f3;

  /* Hackademy brand accents */
  --color-primary: #7755ab;
  --color-primary-soft: #ae99e7;
  --color-primary-hover: #594082;
  --color-secondary: #c0f75b;
  --color-secondary-hover: #d3ff89;
  --color-coral: #f0b493;
  --color-on-secondary: #20221f;

  /* Typography */
  --color-text-primary: #20221f;
  --color-text-secondary: #474b40;
  --color-text-muted: #62675a;

  /* Borders, grids & shadows */
  --color-border: #d5d3c8;
  --color-border-strong: #20221f;
  --color-grid: #c4c9b7;
  --color-grid-subtle: rgba(32, 34, 31, 0.055);
  --color-shadow: rgba(32, 34, 31, 0.14);

  /* Semantic risk & status indicators */
  --color-critical: #913c23;
  --color-high: #92623c;
  --color-warning: #f59e0b;
  --color-warning-ink: #20221f;
  --color-success: #4f6d2c;
  --color-success-badge: #527633;
  --color-badge-ink: #fffef8;

  /* Heatmap ramp */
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
    --color-grid-subtle: rgba(174, 153, 231, 0.06);
    --color-shadow: rgba(0, 0, 0, 0.45);

    --color-critical: #f87171;
    --color-high: #f0b493;
    --color-warning: #f59e0b;
    --color-warning-ink: #20221f;
    --color-success: #c0f75b;
    --color-success-badge: #34d399;
    --color-badge-ink: #14171b;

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
  --color-grid-subtle: rgba(174, 153, 231, 0.06);
  --color-shadow: rgba(0, 0, 0, 0.45);

  --color-critical: #f87171;
  --color-high: #f0b493;
  --color-warning: #f59e0b;
  --color-warning-ink: #20221f;
  --color-success: #c0f75b;
  --color-success-badge: #34d399;
  --color-badge-ink: #14171b;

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
html { scroll-behavior: smooth; }
::selection { background: var(--color-primary-soft); color: var(--color-on-secondary); }
body {
  margin: 0;
  background: var(--color-background);
  color: var(--color-text-primary);
  font: 15px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif;
}
a { color: inherit; }
a:focus-visible, button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.wrap { max-width: 1180px; margin: 0 auto; padding: 0 20px; }

/* Navigation */
.nav {
  position: sticky;
  top: 0;
  z-index: 50;
  background: var(--color-background);
  border-bottom: 1px solid var(--color-border);
}
.nav-inner {
  max-width: 1180px;
  margin: 0 auto;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  font-size: 16px;
  text-decoration: none;
  letter-spacing: -0.02em;
}
.brand-mark {
  display: inline-grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 6px;
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border: 1px solid var(--color-border-strong);
  font-size: 13px;
  font-weight: 800;
}
.nav-links {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-left: auto;
  flex-wrap: wrap;
}
.nav-links a {
  text-decoration: none;
  color: var(--color-text-secondary);
  font-size: 13.5px;
  font-weight: 500;
}
.nav-links a:hover, .nav-links a.current { color: var(--color-primary); font-weight: 600; }
.nav-actions { display: flex; align-items: center; gap: 10px; }
#themeBtn {
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  border-radius: 8px;
  padding: 6px 12px;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
}
#themeBtn:hover {
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}

/* Buttons */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px 18px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  border: 1px solid var(--color-border);
  cursor: pointer;
}
.btn-primary {
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}
.btn-primary:hover { background: var(--color-secondary-hover); }
.btn-secondary {
  background: var(--color-surface);
  color: var(--color-text-primary);
  border-color: var(--color-border);
}
.btn-secondary:hover {
  background: var(--color-accent-tint);
  border-color: var(--color-primary);
  color: var(--color-primary);
}
.btn-sm { padding: 6px 12px; font-size: 13px; }

/* Hero */
.hero {
  padding: 56px 0 48px;
  border-bottom: 1px solid var(--color-border);
  background-image:
    linear-gradient(var(--color-grid-subtle) 1px, transparent 1px),
    linear-gradient(90deg, var(--color-grid-subtle) 1px, transparent 1px);
  background-size: 32px 32px;
}
.hero-grid {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 36px;
  align-items: center;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--color-accent-tint);
  color: var(--color-primary);
  border: 1px solid var(--color-border);
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 14px;
}
.hero h1 {
  font-size: clamp(28px, 3.6vw, 42px);
  line-height: 1.15;
  letter-spacing: -0.025em;
  margin: 0 0 10px;
}
.tagline {
  font-size: 17px;
  font-weight: 600;
  color: var(--color-primary);
  margin: 0 0 14px;
}
.hero-desc {
  color: var(--color-text-secondary);
  font-size: 15px;
  max-width: 540px;
  margin: 0 0 22px;
}
.hero-cta { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 18px; }
.hero-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 12.5px;
  color: var(--color-text-muted);
}
.hero-stats strong { color: var(--color-text-primary); }

/* Product Preview Card */
.preview-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  box-shadow: 0 8px 24px var(--color-shadow);
  overflow: hidden;
}
.preview-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  background: var(--color-surface-elevated);
  border-bottom: 1px solid var(--color-border);
  font-size: 12px;
  color: var(--color-text-secondary);
  font-weight: 600;
}
.preview-dots { display: inline-flex; gap: 5px; }
.preview-dots span {
  width: 8px; height: 8px; border-radius: 50%;
  background: var(--color-grid);
}
.preview-body { padding: 14px; }
.p-tiles {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}
.p-tile {
  background: var(--color-background);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  padding: 9px 10px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.p-label { font-size: 11px; color: var(--color-text-muted); }
.p-val { font-size: 20px; line-height: 1.2; font-variant-numeric: tabular-nums; }
.p-meta { font-size: 10.5px; font-weight: 600; }
.p-meta.st-good { color: var(--color-success); }
.p-meta.st-warn { color: var(--color-high); }
.p-meta.st-bad { color: var(--color-critical); }

.preview-heat-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 6px;
}
.preview-heat-head span { font-size: 12px; font-weight: 600; }
.preview-heat-head small { font-size: 11px; color: var(--color-text-muted); }
.m-heat {
  display: grid;
  grid-template-columns: 16px repeat(5, 1fr);
  gap: 3px;
}
.m-axis {
  display: flex; align-items: center; justify-content: center;
  font-size: 10px; color: var(--color-text-muted);
}
.m-cell {
  aspect-ratio: 2.1;
  border-radius: 4px;
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 600; font-variant-numeric: tabular-nums;
}
.lvl-0 { background: var(--color-heat-0); color: var(--color-text-muted); }
.lvl-1 { background: var(--color-heat-1); color: var(--color-heat-ink-light); }
.lvl-2 { background: var(--color-heat-2); color: var(--color-heat-ink-light); }
.lvl-3 { background: var(--color-heat-3); color: var(--color-heat-ink-light); }
.lvl-4 { background: var(--color-heat-4); color: var(--color-heat-ink-dark); }
.lvl-5 { background: var(--color-heat-5); color: var(--color-heat-ink-dark); }
.lvl-6 { background: var(--color-heat-6); color: var(--color-heat-ink-dark); }
:root[data-theme="dark"] .lvl-1,
:root[data-theme="dark"] .lvl-2,
:root[data-theme="dark"] .lvl-3 { color: var(--color-heat-ink-dark); }
:root[data-theme="dark"] .lvl-6 { color: var(--color-heat-ink-light); }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .lvl-1,
  :root:not([data-theme="light"]) .lvl-2,
  :root:not([data-theme="light"]) .lvl-3 { color: var(--color-heat-ink-dark); }
  :root:not([data-theme="light"]) .lvl-6 { color: var(--color-heat-ink-light); }
}
.preview-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 9px 14px;
  border-top: 1px solid var(--color-border);
  background: var(--color-surface-elevated);
  font-size: 12px;
  color: var(--color-text-muted);
}
.preview-foot a {
  color: var(--color-primary);
  font-weight: 600;
  text-decoration: none;
}
.preview-foot a:hover { text-decoration: underline; }

/* Sections */
section { padding: 48px 0; border-bottom: 1px solid var(--color-border); }
.section-head { margin-bottom: 24px; max-width: 720px; }
.section-head h2 {
  font-size: 22px;
  letter-spacing: -0.02em;
  margin: 0 0 6px;
}
.section-head p {
  margin: 0;
  color: var(--color-text-secondary);
  font-size: 14.5px;
}

/* Grids & Cards */
.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
.grid-5 { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }

.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 10px;
  padding: 18px;
}
.card h3 { font-size: 15px; margin: 0 0 6px; }
.card p { margin: 0; color: var(--color-text-secondary); font-size: 13.5px; }

.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}
.badge {
  display: inline-block;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid var(--color-border);
}
.badge-live {
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}
.badge-planned {
  background: var(--color-surface-elevated);
  color: var(--color-text-muted);
}
.badge-accent {
  background: var(--color-accent-tint);
  color: var(--color-primary);
}

/* Planned strip */
.planned-box {
  margin-top: 18px;
  background: var(--color-surface-elevated);
  border: 1px solid var(--color-border);
  border-radius: 10px;
  padding: 16px 18px;
}
.planned-box h3 { font-size: 14px; margin: 0 0 6px; }
.planned-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

/* Workflow steps */
.step-num {
  display: inline-grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 6px;
  background: var(--color-accent-tint);
  color: var(--color-primary);
  font-size: 12.5px;
  font-weight: 700;
  margin-bottom: 10px;
}
.step-meta {
  margin-top: 8px;
  font-size: 12px;
  color: var(--color-text-muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

/* Note / Disclaimer */
.disclaimer {
  margin-top: 16px;
  padding: 12px 14px;
  border-left: 3px solid var(--color-primary);
  background: var(--color-surface);
  border-top: 1px solid var(--color-border);
  border-right: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
  border-radius: 0 8px 8px 0;
  font-size: 13px;
  color: var(--color-text-secondary);
}

/* Tech stack */
.stack-tag {
  font-size: 12px;
  color: var(--color-primary);
  font-weight: 600;
  margin-bottom: 4px;
}

/* Documentation / Coming Soon panel */
.doc-panel {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 10px;
  padding: 20px 22px;
}
.doc-panel p { margin: 4px 0 0; color: var(--color-text-secondary); font-size: 13.5px; max-width: 640px; }
.doc-actions { display: flex; gap: 10px; flex-wrap: wrap; }

/* Footer */
footer {
  padding: 32px 0 44px;
  color: var(--color-text-muted);
  font-size: 13px;
}
.footer-grid {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 20px;
  flex-wrap: wrap;
}
.footer-links { display: flex; gap: 18px; flex-wrap: wrap; }
.footer-links a { text-decoration: none; color: var(--color-text-secondary); }
.footer-links a:hover { color: var(--color-primary); }

/* Responsive */
@media (max-width: 960px) {
  .hero-grid { grid-template-columns: 1fr; }
  .grid-4 { grid-template-columns: repeat(2, 1fr); }
  .grid-3 { grid-template-columns: repeat(2, 1fr); }
  .grid-5 { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 640px) {
  .hero { padding: 36px 0 32px; }
  section { padding: 36px 0; }
  .grid-4, .grid-3, .grid-2, .grid-5 { grid-template-columns: 1fr; }
  .nav-links { width: 100%; margin-left: 0; gap: 12px; }
}
__SHARED_THEME_CSS__
__EDITORIAL_CSS__
</style>
</head>
<body>
__AMBIENT_GRID__

<nav class="nav" aria-label="Primary navigation">
  <div class="nav-inner">
    <a class="brand" href="./index.html">
      <span class="brand-mark" aria-hidden="true">r</span>
      <span>rskd</span>
    </a>
    <div class="nav-links">
      __NAV_LINKS__
    </div>
    <div class="nav-actions">
      __THEME_BTN__
    </div>
  </div>
</nav>

<main id="top">
  <!-- 1. Hero section -->
  <header class="hero">
    <div class="wrap hero-grid">
      <div>
        <span class="eyebrow">__IC_SHIELD__ Cybersecurity GRC · Risk &amp; KPI Intelligence</span>
        <h1>rskd – Cybersecurity Risk Intelligence</h1>
        <p class="tagline">Identify risks. Quantify threats. Strengthen security.</p>
        <p class="hero-desc">
          A transparent, file-based cyber risk register and security metrics platform that turns raw findings,
          phishing campaigns, and patching records into an executive-ready reporting view — without heavy GRC
          platform overhead.
        </p>
        <div class="hero-cta">
          <a class="btn btn-primary" href="./dashboard.html">__IC_DASH__ Explore Dashboard __IC_ARROW__</a>
          <a class="btn btn-secondary" href="./docs.html">__IC_BOOK__ Explore Documentation</a>
        </div>
        <div class="hero-stats">
          <span><strong>__N_RISKS__</strong> tracked risks</span>
          <span><strong>__N_FINDINGS__</strong> security findings</span>
          <span><strong>__N_CAMPAIGNS__</strong> phishing campaigns</span>
          <span><strong>__HIGH_RISKS__</strong> high residual risks</span>
        </div>
      </div>

      <aside class="preview-card" aria-label="Live dashboard preview">
        <div class="preview-bar">
          <span class="preview-dots" aria-hidden="true"><span></span><span></span><span></span></span>
          <span>Security Risk &amp; KPI Dashboard · Live Data Preview</span>
        </div>
        <div class="preview-body">
          <div class="p-tiles">
            __PREVIEW_TILES__
          </div>
          <div class="preview-heat-head">
            <span>Residual risk heatmap (5×5)</span>
            <small>Likelihood × Impact</small>
          </div>
          <div class="m-heat" role="img" aria-label="5 by 5 residual risk heatmap showing risk counts by likelihood and impact">
            __MINI_HEATMAP__
          </div>
        </div>
        <div class="preview-foot">
          <span>Computed from <code>data/*.csv</code> · __TODAY__</span>
          <a href="./dashboard.html">Open full dashboard →</a>
        </div>
      </aside>
    </div>
  </header>

  <!-- 2. About the platform -->
  <section id="about">
    <div class="wrap">
      <div class="section-head">
        <h2>About the platform</h2>
        <p>
          rskd helps security analysts, GRC teams, and cybersecurity learners run a disciplined risk
          management and metrics program using plain CSV files and reproducible Python calculations.
        </p>
      </div>
      <div class="grid-5">
        <div class="card">
          <h3>Risk identification</h3>
          <p>Catalog organizational assets, threats, vulnerabilities, owners, and ISO 27001 Annex A control references in a structured register.</p>
        </div>
        <div class="card">
          <h3>Risk quantification</h3>
          <p>Score both inherent and residual exposure on a 5×5 likelihood × impact matrix banded into Low, Medium, and High tiers.</p>
        </div>
        <div class="card">
          <h3>Risk monitoring</h3>
          <p>Visualize residual risk concentrations on an interactive heatmap and surface the top risks requiring management decisions.</p>
        </div>
        <div class="card">
          <h3>Remediation tracking</h3>
          <p>Track open findings by age bucket and measure adherence to severity-based SLAs (Critical __SLA_CRIT__d, High __SLA_HIGH__d, Medium __SLA_MED__d).</p>
        </div>
        <div class="card">
          <h3>Performance measurement</h3>
          <p>Evaluate quarterly security trends across MTTR, phishing simulation outcomes, and patching speed against explicit program targets.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- 3. Key capabilities -->
  <section id="capabilities">
    <div class="wrap">
      <div class="section-head">
        <h2>Key capabilities</h2>
        <p>Every capability below is implemented and generated directly from the repository's CSV datasets and tested KPI rules.</p>
      </div>
      <div class="grid-3">
        <div class="card">
          <div class="card-top"><h3>__IC_SHIELD__ Risk Register</h3><span class="badge badge-live">Implemented</span></div>
          <p>Full __N_RISKS__-risk register mapping assets, threats, treatments (Mitigate, Accept, Transfer), inherent vs. residual scores, owners, and ISO 27001 Annex A references.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>__IC_HEAT__ Risk Heatmap</h3><span class="badge badge-live">Implemented</span></div>
          <p>Interactive 5×5 residual risk matrix plotting likelihood against impact with hover tooltips listing the exact risks in every cell.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>__IC_TARGET__ Security KPIs</h3><span class="badge badge-live">Implemented</span></div>
          <p>Auto-generated executive narrative and KPI tiles with quarter-over-quarter deltas and explicit On Target, Attention, and Off Target status indicators.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>__IC_CHECK__ SLA Monitoring</h3><span class="badge badge-live">Implemented</span></div>
          <p>3-month rolling percentage of resolved findings closed within severity SLAs, plotted against the __SLA_TARGET__% program target line.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>__IC_CLOCK__ MTTR Tracking</h3><span class="badge badge-live">Implemented</span></div>
          <p>3-month rolling mean time to remediate across Critical, High, and Medium severities, paired with open findings aging by severity.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>__IC_WRENCH__ Patch Latency</h3><span class="badge badge-live">Implemented</span></div>
          <p>Median days from vendor patch release to deployment across Servers, Endpoints, Network devices, Cloud workloads, and Databases.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>__IC_MAIL__ Phishing Metrics</h3><span class="badge badge-live">Implemented</span></div>
          <p>Monthly phishing simulation click rate vs. report rate trends across __N_CAMPAIGNS__ campaigns, tracked against the &lt; __PHISH_TARGET__% click target.</p>
        </div>
      </div>

      <div class="planned-box">
        <div class="card-top" style="margin-bottom:4px">
          <h3>Planned platform enhancements (Roadmap)</h3>
          <span class="badge badge-planned">Planned</span>
        </div>
        <p style="margin:0;color:var(--color-text-secondary);font-size:13.5px">
          Future backend &amp; enterprise evolution items (not yet implemented):
        </p>
        <div class="planned-list">
          <span class="badge badge-planned">REST API &amp; PostgreSQL</span>
          <span class="badge badge-planned">Authentication &amp; RBAC</span>
          <span class="badge badge-planned">Scanner / Ticket Import Adapters</span>
          <span class="badge badge-planned">Docker Deployment</span>
        </div>
      </div>
    </div>
  </section>

  <!-- 4. Frameworks and standards -->
  <section id="frameworks">
    <div class="wrap">
      <div class="section-head">
        <h2>Frameworks and standards</h2>
        <p>rskd aligns its risk scoring structure, control references, and reporting cadence with widely adopted cybersecurity and GRC frameworks.</p>
      </div>
      <div class="grid-3">
        <div class="card">
          <div class="card-top"><h3>ISO/IEC 27001 &amp; ISO 27005</h3><span class="badge badge-accent">Control &amp; Risk Alignment</span></div>
          <p>Each risk register entry maps to an ISO/IEC 27001:2022 Annex A control reference for audit traceability, and the 5×5 likelihood × impact matrix follows ISO 27005 qualitative scoring practices.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>NIST Cybersecurity Framework</h3><span class="badge badge-accent">Risk &amp; Metrics Alignment</span></div>
          <p>Supports NIST CSF outcomes across Identify, Protect, Detect, and Respond through residual risk tracking, patching speed, phishing awareness, and remediation metrics, with 5×5 scales consistent with NIST SP 800-30.</p>
        </div>
        <div class="card">
          <div class="card-top"><h3>COBIT</h3><span class="badge badge-accent">Governance Alignment</span></div>
          <p>Reinforces IT governance and risk management accountability through named risk owners, explicit KPI targets, quarterly executive reporting, and documented treatment decisions.</p>
        </div>
      </div>
      <div class="disclaimer">
        <strong>Alignment notice:</strong> rskd maps concepts, scoring scales, and control references to ISO/IEC 27001,
        NIST CSF / SP 800-30, and COBIT for structured reporting and learning. It does not claim formal certification
        or full regulatory compliance.
      </div>
    </div>
  </section>

  <!-- 5. How it works -->
  <section id="workflow">
    <div class="wrap">
      <div class="section-head">
        <h2>How it works</h2>
        <p>A deterministic, reproducible pipeline transforms plain CSV exports into a self-contained HTML dashboard with no backend database required.</p>
      </div>
      <div class="grid-4">
        <div class="card">
          <div class="step-num">1</div>
          <h3>Security Data</h3>
          <p>Ingests structured CSV records for risks, findings, phishing campaigns, and patch deployments — seeded deterministically or replaced with real exports.</p>
          <div class="step-meta">data/*.csv · generate_data.py</div>
        </div>
        <div class="card">
          <div class="step-num">2</div>
          <h3>Risk Processing</h3>
          <p>Applies shared, unit-tested SLA thresholds, age buckets, 5×5 risk banding, and target status rules from a centralized Python rules module.</p>
          <div class="step-meta">kpis.py · tests/test_kpis.py</div>
        </div>
        <div class="card">
          <div class="step-num">3</div>
          <h3>KPI Calculation</h3>
          <p>Computes 3-month rolling SLA and MTTR series, quarter-over-quarter deltas, median patch latency, heatmap counts, and an executive summary narrative.</p>
          <div class="step-meta">build_dashboard.py · pandas</div>
        </div>
        <div class="card">
          <div class="step-num">4</div>
          <h3>Dashboard Visualization</h3>
          <p>Bundles Chart.js locally and outputs a single self-contained HTML dashboard with interactive charts, hover tooltips, table fallbacks, and light/dark themes.</p>
          <div class="step-meta">dist/dashboard.html · Chart.js</div>
        </div>
      </div>
    </div>
  </section>

  <!-- 6. Technology stack -->
  <section id="stack">
    <div class="wrap">
      <div class="section-head">
        <h2>Technology stack</h2>
        <p>Built deliberately with lightweight, inspectable tools already present in this repository — zero external runtime dependencies.</p>
      </div>
      <div class="grid-3">
        <div class="card">
          <div class="stack-tag">Core Engine</div>
          <h3>Python 3</h3>
          <p>Powers the KPI rules engine (<code>kpis.py</code>), deterministic data seeder (<code>generate_data.py</code>), and static HTML builders.</p>
        </div>
        <div class="card">
          <div class="stack-tag">Data Processing</div>
          <h3>pandas (&ge; 2.0)</h3>
          <p>Handles CSV parsing, rolling 3-month KPI windows, severity grouping, median latency aggregation, and risk ranking.</p>
        </div>
        <div class="card">
          <div class="stack-tag">Data Visualization</div>
          <h3>Chart.js v4.4.1</h3>
          <p>Vendored locally in <code>vendor/chart.umd.js</code> and inlined into the dashboard for offline-ready line and bar charts with custom target lines.</p>
        </div>
        <div class="card">
          <div class="stack-tag">Frontend</div>
          <h3>HTML5, CSS3 &amp; Vanilla JS</h3>
          <p>Centralized <code>:root</code> CSS design tokens, responsive CSS Grid layouts, accessible table fallbacks, and light/dark mode toggling.</p>
        </div>
        <div class="card">
          <div class="stack-tag">Storage</div>
          <h3>Schema-Documented CSVs</h3>
          <p>Plain-text files in <code>data/</code> that can be version-controlled, audited, or swapped with scanner and ticketing exports.</p>
        </div>
        <div class="card">
          <div class="stack-tag">Quality &amp; CI</div>
          <h3>pytest &amp; GitHub Actions</h3>
          <p>Automated unit tests in <code>tests/test_kpis.py</code> and CI verification in <code>.github/workflows/ci.yml</code> on every push and pull request.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- Documentation & Project Info section (consolidated) -->
  <section id="documentation">
    <div class="wrap">
      <div class="doc-panel" style="margin-bottom:18px">
        <div>
          <span class="badge badge-live" style="margin-bottom:8px">Knowledge Center · Methodology · Architecture</span>
          <h2 style="font-size:19px;margin:0">Documentation, Interactive Methodology &amp; Architecture</h2>
          <p>
            Everything is unified inside the Docs hub: cybersecurity articles, the interactive 5×5 Risk Calculator
            &amp; Heatmap, system architecture diagrams, and setup instructions.
          </p>
        </div>
        <div class="doc-actions">
          <a class="btn btn-primary" href="./docs.html">Open Docs →</a>
          <a class="btn btn-secondary" href="./docs.html#interactive-methodology">5×5 Calculator</a>
          <a class="btn btn-secondary" href="./playground.html">Try Playground</a>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <h3>Development Journey &amp; Contributions</h3>
          <p style="margin-bottom:10px">
            Built incrementally from a deterministic CSV risk register and tested KPI engine (<code>kpis.py</code>)
            into a unified 4-page cybersecurity platform with zero external runtime dependencies.
            Contributions are welcome via feature branches (<code>feature/&lt;name&gt;</code>) with passing
            <code>python -m pytest tests/ -q</code> checks.
          </p>
          <div class="doc-actions">
            <a class="btn btn-secondary btn-sm" href="__REPO_URL__" target="_blank" rel="noopener noreferrer">GitHub Repository →</a>
            <a class="btn btn-secondary btn-sm" href="__ISSUES_URL__" target="_blank" rel="noopener noreferrer">Report an Issue</a>
          </div>
        </div>
        <div class="card">
          <h3>Maintainer &amp; Project Info</h3>
          <p style="margin-bottom:6px">
            <strong style="color:var(--color-text-primary)">__DEV_NAME__</strong> ·
            <span style="color:var(--color-text-muted)">__DEV_ROLE__</span>
          </p>
          <p style="margin-bottom:10px">__DEV_BIO__</p>
          <a class="btn btn-secondary btn-sm" href="__DEV_GITHUB__" target="_blank" rel="noopener noreferrer">GitHub Profile →</a>
        </div>
      </div>
    </div>
  </section>
</main>

<!-- 7. Footer -->
<footer>
  <div class="wrap footer-grid">
    <div>
      <strong style="color:var(--color-text-primary)">rskd – Cybersecurity Risk Intelligence</strong>
      <div style="margin-top:4px">File-based cyber risk register &amp; security KPI dashboard · Demo data is synthetic</div>
      <div style="margin-top:4px">&copy; 2026 rskd Contributors.</div>
    </div>
    <div class="footer-links" aria-label="Footer navigation">
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html">Docs</a>
      <a href="./playground.html">Playground</a>
      <a href="__REPO_URL__" target="_blank" rel="noopener noreferrer">GitHub</a>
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
        .replace("__EDITORIAL_CSS__", EDITORIAL_SURFACES_CSS)
        .replace("__AMBIENT_GRID__", AMBIENT_GRID_HTML)
        .replace("__THEME_BTN__", render_theme_button())
        .replace("__NAV_LINKS__", render_nav_links("./index.html"))
        .replace("__THEME_TOGGLE_JS__", render_theme_toggle_js())
        .replace("__IC_SHIELD__", icon("shield", 15))
        .replace("__IC_DASH__", icon("dashboard", 15))
        .replace("__IC_BOOK__", icon("book", 15))
        .replace("__IC_ARROW__", icon("arrow-right", 15))
        .replace("__IC_HEAT__", icon("heatmap", 15))
        .replace("__IC_TARGET__", icon("target", 15))
        .replace("__IC_CHECK__", icon("check", 15))
        .replace("__IC_CLOCK__", icon("clock", 15))
        .replace("__IC_WRENCH__", icon("wrench", 15))
        .replace("__IC_MAIL__", icon("mail", 15))
        .replace("__N_RISKS__", str(m["n_risks"]))
        .replace("__N_FINDINGS__", str(m["n_findings"]))
        .replace("__N_CAMPAIGNS__", str(m["n_campaigns"]))
        .replace("__HIGH_RISKS__", str(m["high_risks"]))
        .replace("__PREVIEW_TILES__", render_preview_tiles(m))
        .replace("__MINI_HEATMAP__", render_mini_heatmap(m["heat"]))
        .replace("__SLA_CRIT__", str(SLA_DAYS["Critical"]))
        .replace("__SLA_HIGH__", str(SLA_DAYS["High"]))
        .replace("__SLA_MED__", str(SLA_DAYS["Medium"]))
        .replace("__SLA_TARGET__", str(TARGETS["sla_pct"]["target"]))
        .replace("__PHISH_TARGET__", str(TARGETS["phish_click"]["target"]))
        .replace("__REPO_URL__", REPO_URL)
        .replace("__ISSUES_URL__", ISSUES_URL)
        .replace("__DEV_NAME__", dev["name"])
        .replace("__DEV_ROLE__", dev["role"])
        .replace("__DEV_BIO__", dev["bio"])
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

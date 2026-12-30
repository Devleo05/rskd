#!/usr/bin/env python3
"""Compute KPIs from data/*.csv and render a self-contained HTML dashboard
(dist/dashboard.html) with an executive layer and an operational layer.
"""
import argparse
import html as html_lib
import json
from datetime import date
from pathlib import Path
from typing import Any

from analytics import SEVERITIES, load_and_compute
from kpis import AGE_BUCKETS, TARGETS, tile_status
from site_nav import PRE_PAINT_THEME_SCRIPT, render_theme_toggle_js, render_topbar
from site_theme import FONT_LINKS_HTML, SHARED_THEME_CSS

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)

STATUS_META = {"good": ("\u2713", "On target"), "warn": ("!", "Attention"), "bad": ("\u2717", "Off target")}


class SafeHtml(str):
    """Marker type for trusted HTML fragments that should not be escaped again."""


def safe_json_for_script(obj: Any) -> str:
    """Serialize JSON safely for inline <script> embedding (prevents </script> breakout)."""
    return (
        json.dumps(obj)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _escape_cell(value: Any) -> str:
    if isinstance(value, SafeHtml):
        return str(value)
    return html_lib.escape("" if value is None else str(value), quote=True)


def tile_html(label, value, delta, unit, up_good, kpi, now_value):
    good = (delta <= 0) ^ up_good if delta != 0 else True
    sign = "+" if delta > 0 else "\u2212" if delta < 0 else "\u00b1"
    cls = "good" if good else "bad"
    st = tile_status(kpi, now_value)
    icon, word = STATUS_META[st]
    tgt = TARGETS[kpi]["label"]
    return (f'<div class="tile"><div class="tile-label">{html_lib.escape(label)}</div>'
            f'<div class="tile-value">{html_lib.escape(value)}</div>'
            f'<div class="tile-delta {cls}">{sign}{abs(delta):.0f} {html_lib.escape(unit)}</div>'
            f'<div class="tile-status st-{st}"><span class="st-ic">{icon}</span> {word} \u00b7 {html_lib.escape(tgt)}</div></div>')


def table_html(headers, rows_):
    head = "".join(f"<th>{_escape_cell(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{_escape_cell(c)}</td>" for c in row) + "</tr>" for row in rows_)
    return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def data_table(headers, rows_):
    return f'<details class="tbl"><summary>View data as table</summary>{table_html(headers, rows_)}</details>'

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Security Risk & KPI Dashboard</title>
__FONT_LINKS__
__PRE_PAINT__
<script>__CHARTJS__</script>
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
  --color-shadow: rgba(32, 34, 31, 0.14);

  /* Semantic risk & status indicators (from Hackademy) */
  --color-critical: #913c23;
  --color-high: #92623c;
  --color-warning: #f59e0b;
  --color-warning-ink: #20221f;
  --color-success: #4f6d2c;
  --color-success-badge: #527633;
  --color-badge-ink: #fffef8;

  /* Chart series & heatmap scale */
  --color-series-1: #913c23;
  --color-series-2: #f59e0b;
  --color-series-3: #7755ab;
  --color-chart-primary: #7755ab;
  --color-chart-alert: #913c23;
  --color-chart-positive: #527633;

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
    --color-shadow: rgba(0, 0, 0, 0.45);

    --color-critical: #f87171;
    --color-high: #f0b493;
    --color-warning: #f59e0b;
    --color-warning-ink: #20221f;
    --color-success: #c0f75b;
    --color-success-badge: #34d399;
    --color-badge-ink: #14171b;

    --color-series-1: #f87171;
    --color-series-2: #f59e0b;
    --color-series-3: #ae99e7;
    --color-chart-primary: #ae99e7;
    --color-chart-alert: #f87171;
    --color-chart-positive: #c0f75b;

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
  --color-shadow: rgba(0, 0, 0, 0.45);

  --color-critical: #f87171;
  --color-high: #f0b493;
  --color-warning: #f59e0b;
  --color-warning-ink: #20221f;
  --color-success: #c0f75b;
  --color-success-badge: #34d399;
  --color-badge-ink: #14171b;

  --color-series-1: #f87171;
  --color-series-2: #f59e0b;
  --color-series-3: #ae99e7;
  --color-chart-primary: #ae99e7;
  --color-chart-alert: #f87171;
  --color-chart-positive: #c0f75b;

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
body { margin: 0; background: var(--color-background); color: var(--color-text-primary);
  font: 14px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 24px 16px 60px; }
header { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; margin-bottom: 4px; }
h1 { font-size: 22px; margin: 0; }
.sub { color: var(--color-text-secondary); font-size: 13px; }
#themeBtn { margin-left: auto; border: 1px solid var(--color-border); background: var(--color-surface);
  color: var(--color-text-secondary); border-radius: 8px; padding: 5px 12px; cursor: pointer; font: inherit; font-size: 13px;
  display: inline-flex; align-items: center; gap: 6px; }
#themeBtn:hover { background: var(--color-secondary); color: var(--color-on-secondary); border-color: var(--color-border-strong); }
#themeBtn:active { background: var(--color-secondary-hover); color: var(--color-on-secondary); }
#themeBtn:focus-visible, summary:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
h2 { font-size: 15px; margin: 26px 0 10px; }
.card { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 10px; padding: 16px 18px; min-width: 0; }
.summary { font-size: 14.5px; color: var(--color-text-primary); }
.summary b { color: var(--color-text-primary); }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr)); gap: 12px; margin-top: 12px; }
.tile { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 10px; padding: 14px 16px; min-width: 0; }
.tile-label { color: var(--color-text-secondary); font-size: 12.5px; }
.tile-value { font-size: 30px; font-weight: 600; margin: 2px 0; }
.tile-delta { font-size: 12.5px; font-weight: 600; }
.tile-delta.good { color: var(--color-success); } .tile-delta.bad { color: var(--color-critical); }
.tile-status { margin-top: 7px; font-size: 11.5px; color: var(--color-text-secondary); border-top: 1px solid var(--color-grid);
  padding-top: 6px; }
.tile-status .st-ic { display: inline-flex; align-items: center; justify-content: center;
  width: 14px; height: 14px; border-radius: 50%; color: var(--color-badge-ink); font-size: 9px; font-weight: 700;
  vertical-align: 1px; margin-right: 2px; }
.st-good .st-ic { background: var(--color-success-badge); } .st-warn .st-ic { background: var(--color-warning); color: var(--color-warning-ink); }
.st-bad .st-ic { background: var(--color-critical); }
.grid2 { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 14px; }
@media (max-width: 860px) { .grid2 { grid-template-columns: minmax(0, 1fr); } }
.chart-card h3, .card h3 { font-size: 13.5px; margin: 0 0 2px; }
.chart-card .note, .card .note { color: var(--color-text-muted); font-size: 12px; margin: 0 0 10px; }
.chart-box { position: relative; height: 240px; max-width: 100%; }
/* heatmap */
.heat { display: grid; grid-template-columns: auto repeat(5, 1fr); gap: 3px; }
.heat .cell { aspect-ratio: 1.6; border-radius: 6px; display: flex; align-items: center;
  justify-content: center; font-weight: 600; font-size: 14px; position: relative; cursor: default; }
.heat .axis { display: flex; align-items: center; justify-content: center;
  color: var(--color-text-muted); font-size: 11px; font-weight: 500; }
.heat-foot { color: var(--color-text-muted); font-size: 11px; display: flex; justify-content: space-between; margin-top: 6px; }
#heatTip { position: fixed; z-index: 10; background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 8px; padding: 8px 10px; font-size: 12px; max-width: 300px; box-shadow: 0 4px 14px var(--color-shadow);
  pointer-events: none; display: none; }
#heatTip b { display: block; margin-bottom: 2px; color: var(--color-primary); }
table { border-collapse: collapse; width: 100%; font-size: 12.5px; }
th { text-align: left; color: var(--color-text-secondary); font-weight: 600; border-bottom: 1px solid var(--color-grid); padding: 6px 8px; }
td { border-bottom: 1px solid var(--color-grid); padding: 5px 8px; font-variant-numeric: tabular-nums; }
tbody tr:hover { background: var(--color-surface-hover); }
.score { font-weight: 600; }
.s15, .s16, .s17, .s18, .s19, .s20, .s21, .s22, .s23, .s24, .s25 { color: var(--color-critical); }
.s8, .s9, .s10, .s11, .s12, .s13, .s14 { color: var(--color-high); }
.s1, .s2, .s3, .s4, .s5, .s6, .s7 { color: var(--color-success); }
details.tbl { margin-top: 8px; overflow-x: auto; max-width: 100%; }
details.tbl summary, details.reg summary { color: var(--color-text-secondary); font-size: 12.5px; cursor: pointer; }
details.tbl summary:hover, details.reg summary:hover { color: var(--color-primary); }
details.reg { margin-top: 14px; }
details.reg .card-inner { overflow-x: auto; margin-top: 10px; max-width: 100%; }
@media (max-width: 600px) {
  .wrap { padding: 18px 12px 48px; }
  .card { padding: 14px; }
  .tile-value { font-size: 26px; }
  .heat .cell { font-size: 12.5px; }
}
footer { color: var(--color-text-muted); font-size: 12px; margin-top: 30px; }
/* optional live-API toolbar, modals & assistant drawer (hidden in offline/static mode) */
#liveBar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin: 12px 0 4px;
  padding: 10px 14px; border-radius: 10px; background: var(--color-surface); border: 1px solid var(--color-primary); }
#liveBar[hidden] { display: none; }
.live-pill { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600;
  color: var(--color-success); margin-right: auto; }
.live-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--color-success); display: inline-block; }
.live-btn { border: 1px solid var(--color-border); background: var(--color-surface-elevated);
  color: var(--color-text-primary); border-radius: 8px; padding: 6px 11px; font: 600 12.5px/1.2 var(--font-sans); cursor: pointer; }
.live-btn:hover { background: var(--color-secondary); color: var(--color-on-secondary); border-color: var(--color-border-strong); }
.live-btn.primary { background: var(--color-primary); color: var(--color-badge-ink); border-color: var(--color-primary); }
.live-btn.primary:hover { background: var(--color-primary-hover); color: var(--color-badge-ink); }
.live-modal-bg { position: fixed; inset: 0; z-index: 80; background: rgba(0, 0, 0, 0.55);
  display: flex; align-items: center; justify-content: center; padding: 16px; }
.live-modal-bg[hidden] { display: none; }
.live-modal { width: min(560px, 100%); max-height: 88vh; overflow-y: auto; background: var(--color-surface);
  border: 1px solid var(--color-border-strong); border-radius: 12px; padding: 18px 20px; box-shadow: 0 12px 32px var(--color-shadow); }
.live-modal h3 { margin: 0 0 10px; font-size: 16px; display: flex; justify-content: space-between; align-items: center; }
.live-modal label { display: block; font-size: 12px; color: var(--color-text-secondary); margin: 8px 0 3px; font-weight: 600; }
.live-modal input, .live-modal select, .live-modal textarea { width: 100%; padding: 7px 10px; border-radius: 8px;
  border: 1px solid var(--color-border); background: var(--color-background); color: var(--color-text-primary); font: 13px var(--font-sans); }
.live-modal textarea { font-family: var(--font-mono); font-size: 12px; min-height: 120px; }
.live-row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.live-actions { display: flex; gap: 8px; justify-content: flex-end; margin-top: 14px; }
.live-msg { margin-top: 10px; font-size: 12.5px; color: var(--color-text-secondary); white-space: pre-wrap; }
.insight-item { border-top: 1px solid var(--color-grid); padding: 8px 0; font-size: 12.5px; }
#assistantFab { position: fixed; right: 20px; bottom: 20px; z-index: 40; border: 1px solid var(--color-border-strong);
  background: var(--color-primary); color: var(--color-badge-ink); border-radius: 999px; padding: 9px 16px;
  font: 600 13px/1 var(--font-sans); cursor: pointer; box-shadow: 0 4px 14px var(--color-shadow); }
#assistantFab:hover { background: var(--color-primary-hover); }
#assistantDrawer { position: fixed; right: 20px; bottom: 68px; z-index: 45; width: min(390px, calc(100vw - 32px));
  background: var(--color-surface); border: 1px solid var(--color-border-strong); border-radius: 12px;
  padding: 14px; box-shadow: 0 10px 28px var(--color-shadow); }
#assistantDrawer h3 { margin: 0 0 6px; font-size: 14px; display: flex; justify-content: space-between; align-items: center; }
#assistantDrawer form { display: flex; gap: 6px; margin-top: 8px; }
#assistantDrawer input { flex: 1; padding: 7px 10px; border-radius: 8px; border: 1px solid var(--color-border);
  background: var(--color-background); color: var(--color-text-primary); font: 13px var(--font-sans); }
#assistantDrawer button[type="submit"] { border: 1px solid var(--color-border-strong); background: var(--color-secondary);
  color: var(--color-on-secondary); border-radius: 8px; padding: 0 12px; font-weight: 600; cursor: pointer; }
#assistantOut { margin-top: 10px; font-size: 12.5px; color: var(--color-text-primary); max-height: 220px; overflow-y: auto; }
#assistantCitations { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px; }
#assistantCitations span { font-family: var(--font-mono); font-size: 11px; padding: 2px 6px; border-radius: 6px;
  background: var(--color-accent-tint); color: var(--color-primary); }
__SHARED_THEME_CSS__
</style>
</head>
<body>
__TOPBAR__
<div class="wrap">
<header>
  <h1>Security Risk &amp; KPI Dashboard</h1>
  <span class="sub" id="dashSub">Example Corp · reporting period __PERIOD__ · generated __TODAY__</span>
</header>

<div id="liveBar" hidden>
  <span class="live-pill"><span class="live-dot"></span> Live API Connected (SQLite)</span>
  <button id="btnAddRisk" class="live-btn primary" type="button">+ Add Risk</button>
  <button id="btnIngest" class="live-btn" type="button">Ingest Events</button>
  <button id="btnInsights" class="live-btn" type="button">AI Insights &amp; Summary</button>
  <button id="btnRefresh" class="live-btn" type="button">Refresh</button>
</div>

<h2>Executive summary</h2>
<div class="card summary" id="summaryCard">__SUMMARY__</div>
<div class="tiles" id="tilesGrid">__TILES__</div>

<div class="grid2" style="margin-top:14px">
  <div class="card">
    <h3>Residual risk heatmap</h3>
    <p class="note">Count of risks after treatment · likelihood × impact</p>
    <div class="heat" id="heat"></div>
    <div class="heat-foot"><span>Likelihood →</span><span>↑ Impact</span></div>
  </div>
  <div class="card">
    <h3>Top residual risks</h3>
    <p class="note">Highest risk after current treatment · full register below</p>
    <div id="top5Box" style="overflow-x:auto">__TOP5__</div>
  </div>
</div>

<h2>Operational metrics</h2>
<div class="grid2">
  <div class="card chart-card">
    <h3>Findings remediated within SLA</h3>
    <p class="note">% closed within SLA, 3-month rolling (SLA: Critical 7d · High 30d · Medium 90d)</p>
    <div class="chart-box"><canvas id="slaChart"></canvas></div>
    __SLA_TABLE__
  </div>
  <div class="card chart-card">
    <h3>Mean time to remediate</h3>
    <p class="note">Average days from opened to closed, 3-month rolling</p>
    <div class="chart-box"><canvas id="mttrChart"></canvas></div>
    __MTTR_TABLE__
  </div>
  <div class="card chart-card">
    <h3>Open findings by age</h3>
    <p class="note">Currently open findings, stacked by severity</p>
    <div class="chart-box"><canvas id="agingChart"></canvas></div>
    __AGING_TABLE__
  </div>
  <div class="card chart-card">
    <h3>Phishing simulation results</h3>
    <p class="note">Monthly campaigns · ~200 recipients each</p>
    <div class="chart-box"><canvas id="phishChart"></canvas></div>
    __PHISH_TABLE__
  </div>
</div>
<div class="card chart-card" style="margin-top:14px">
  <h3>Median patch latency by asset class</h3>
  <p class="note">Days from patch release to deployment · last quarter</p>
  <div class="chart-box" style="height:210px"><canvas id="patchChart"></canvas></div>
  __PATCH_TABLE__
</div>

<details class="reg">
  <summary>Full risk register (<span id="registerCount">__NRISKS__</span> risks)</summary>
  <div class="card card-inner" id="registerBox">__REGISTER__</div>
</details>

<footer>Methodology: 5×5 scoring aligned to ISO 27005 / NIST SP 800-30 · data is synthetic demo data ·
built with Python + Chart.js · <span id="src">github.com/Devleo05/rskd</span></footer>
</div>

<div id="heatTip"></div>
<div id="riskModal" class="live-modal-bg" hidden>
  <div class="live-modal" role="dialog" aria-label="Add or Update Risk">
    <h3><span>Add / Update Risk</span><button class="live-btn" type="button" data-close="riskModal">×</button></h3>
    <form id="riskForm">
      <div class="live-row2">
        <div><label for="rfId">Risk ID</label><input id="rfId" required value="R-101"></div>
        <div><label for="rfIso">ISO 27001 Ref</label><input id="rfIso" required value="A.8.28"></div>
      </div>
      <div class="live-row2">
        <div><label for="rfAsset">Asset</label><input id="rfAsset" required value="Public REST API"></div>
        <div><label for="rfOwner">Owner</label><input id="rfOwner" required value="Engineering Lead"></div>
      </div>
      <label for="rfThreat">Threat</label><input id="rfThreat" required value="Unauthenticated API abuse">
      <label for="rfControls">Controls</label><input id="rfControls" value="OAuth2 token validation; rate limiting">
      <div class="live-row2">
        <div><label for="rfLik">Inherent Likelihood (1–5)</label><input id="rfLik" type="number" min="1" max="5" value="4" required></div>
        <div><label for="rfImp">Inherent Impact (1–5)</label><input id="rfImp" type="number" min="1" max="5" value="5" required></div>
      </div>
      <div class="live-row2">
        <div><label for="rfRLik">Residual Likelihood (1–5)</label><input id="rfRLik" type="number" min="1" max="5" value="3" required></div>
        <div><label for="rfRImp">Residual Impact (1–5)</label><input id="rfRImp" type="number" min="1" max="5" value="5" required></div>
      </div>
      <div class="live-row2">
        <div><label for="rfTreat">Treatment</label><select id="rfTreat"><option>Mitigate</option><option>Accept</option><option>Transfer</option><option>Avoid</option></select></div>
        <div><label for="rfStatus">Status</label><select id="rfStatus"><option>Open</option><option>In progress</option><option>Closed</option></select></div>
      </div>
      <div class="live-actions"><button class="live-btn" type="button" data-close="riskModal">Cancel</button><button class="live-btn primary" type="submit">Save Risk</button></div>
      <div id="riskMsg" class="live-msg"></div>
    </form>
  </div>
</div>
<div id="ingestModal" class="live-modal-bg" hidden>
  <div class="live-modal" role="dialog" aria-label="Ingest Security Events">
    <h3><span>Ingest Security Events</span><button class="live-btn" type="button" data-close="ingestModal">×</button></h3>
    <form id="ingestForm">
      <label for="ingSource">Source Format</label>
      <select id="ingSource">
        <option value="splunk">Splunk Notable Events (JSON)</option>
        <option value="sentinel">Microsoft Sentinel Alerts (JSON)</option>
        <option value="qradar">IBM QRadar Offenses (JSON)</option>
        <option value="syslog">Syslog / CEF / LEEF (Lines)</option>
        <option value="json">Generic Security Events (JSON)</option>
      </select>
      <label for="ingPayload">Payload</label>
      <textarea id="ingPayload" required></textarea>
      <div class="live-actions">
        <button id="btnLoadSample" class="live-btn" type="button">Load Sample</button>
        <button class="live-btn" type="button" data-close="ingestModal">Cancel</button>
        <button class="live-btn primary" type="submit">Ingest &amp; Normalize</button>
      </div>
      <div id="ingestMsg" class="live-msg"></div>
    </form>
  </div>
</div>
<div id="insightsModal" class="live-modal-bg" hidden>
  <div class="live-modal" role="dialog" aria-label="AI Insights and Incident Summary">
    <h3><span>AI Insights &amp; Incident Summary</span><button class="live-btn" type="button" data-close="insightsModal">×</button></h3>
    <div id="insightsBody" class="live-msg">Loading...</div>
    <div class="live-actions"><button class="live-btn" type="button" data-close="insightsModal">Close</button></div>
  </div>
</div>
<button id="assistantFab" type="button" hidden aria-controls="assistantDrawer" aria-expanded="false">Ask rskd</button>
<aside id="assistantDrawer" hidden aria-label="Dashboard Assistant">
  <h3><span>Dashboard Assistant</span><button id="assistantClose" type="button" aria-label="Close" style="background:none;border:0;color:var(--color-text-muted);cursor:pointer;font-size:16px">×</button></h3>
  <div class="note" style="margin:0;font-size:11.5px;color:var(--color-text-muted)">Read-only queries backed by rskd KPIs &amp; SQLite</div>
  <form id="assistantForm">
    <input id="assistantInput" type="text" placeholder="e.g. Which critical risks are unresolved > 30 days?" autocomplete="off" required>
    <button type="submit">Ask</button>
  </form>
  <div id="assistantOut"></div>
  <div id="assistantCitations"></div>
</aside>
<script>
let DATA = __PAYLOAD__;

/* ---------- theme ---------- */
__THEME_TOGGLE_JS__
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', renderAll);

function cssVar(name) { return getComputedStyle(root).getPropertyValue(name).trim(); }

/* ---------- heatmap ---------- */
const tip = document.getElementById('heatTip');
function renderHeat() {
  const dark = getComputedStyle(root).colorScheme.includes('dark');
  const ramp = [
    cssVar('--color-heat-1'), cssVar('--color-heat-2'), cssVar('--color-heat-3'),
    cssVar('--color-heat-4'), cssVar('--color-heat-5'), cssVar('--color-heat-6')
  ];
  const inkLight = cssVar('--color-heat-ink-light');
  const inkDark = cssVar('--color-heat-ink-dark');
  const el = document.getElementById('heat');
  el.replaceChildren();
  const maxc = Math.max(...DATA.heat.flat());
  for (let im = 4; im >= 0; im--) {
    const ax = document.createElement('div');
    ax.className = 'axis'; ax.textContent = im + 1;
    el.appendChild(ax);
    for (let li = 0; li < 5; li++) {
      const c = DATA.heat[im][li];
      const cell = document.createElement('div');
      cell.className = 'cell';
      if (c === 0) { cell.style.background = cssVar('--color-heat-0'); cell.style.color = cssVar('--color-text-muted'); }
      else {
        const idx = Math.min(ramp.length - 1, Math.round((c / maxc) * (ramp.length - 1)));
        cell.style.background = ramp[idx];
        cell.style.color = dark ? (idx >= 5 ? inkLight : inkDark) : (idx >= 3 ? inkDark : inkLight);
      }
      cell.textContent = c;
      const items = DATA.heatItems[im][li];
      if (items.length) {
        cell.addEventListener('pointermove', e => {
          tip.replaceChildren();
          const b = document.createElement('b');
          b.textContent = `Likelihood ${li+1} × Impact ${im+1} — ${c} risk${c>1?'s':''}`;
          tip.appendChild(b);
          items.slice(0, 6).forEach(t => { const d = document.createElement('div'); d.textContent = t; tip.appendChild(d); });
          if (items.length > 6) { const d = document.createElement('div'); d.textContent = `… and ${items.length-6} more`; tip.appendChild(d); }
          tip.style.display = 'block';
          const tw = tip.offsetWidth || 260;
          tip.style.left = Math.max(10, Math.min(e.clientX + 14, innerWidth - tw - 10)) + 'px';
          tip.style.top = Math.max(10, Math.min(e.clientY + 14, innerHeight - (tip.offsetHeight || 120) - 10)) + 'px';
        });
        cell.addEventListener('pointerleave', () => tip.style.display = 'none');
      }
      el.appendChild(cell);
    }
  }
  const corner = document.createElement('div'); corner.className = 'axis'; corner.textContent = '';
  el.appendChild(corner);
  for (let li = 1; li <= 5; li++) { const ax = document.createElement('div'); ax.className = 'axis'; ax.textContent = li; el.appendChild(ax); }
}

/* ---------- charts ---------- */
let charts = [];
function baseOpts(yTitle, pct, barLegend) {
  return {
    responsive: true, maintainAspectRatio: false, animation: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: { labels: { color: cssVar('--color-text-secondary'),
        boxWidth: barLegend ? 12 : 18, boxHeight: barLegend ? 12 : 3, font: { size: 12 } } },
      tooltip: { backgroundColor: cssVar('--color-surface'), titleColor: cssVar('--color-text-primary'),
        bodyColor: cssVar('--color-text-primary'), borderColor: cssVar('--color-grid'), borderWidth: 1,
        boxWidth: 10, boxHeight: 2, usePointStyle: false }
    },
    scales: {
      x: { grid: { display: false }, ticks: { color: cssVar('--color-text-muted'), font: { size: 11 } },
           border: { color: cssVar('--color-grid') } },
      y: { grid: { color: cssVar('--color-grid'), lineWidth: 1 }, border: { display: false },
           ticks: { color: cssVar('--color-text-muted'), font: { size: 11 },
                    callback: v => pct ? v + '%' : v },
           title: yTitle ? { display: true, text: yTitle, color: cssVar('--color-text-muted'), font: { size: 11 } } : undefined,
           beginAtZero: true, max: pct ? 100 : undefined }
    }
  };
}
function line(ds, color) {
  return { ...ds, borderColor: color, backgroundColor: color, borderWidth: 2,
    pointRadius: 0, pointHoverRadius: 5, pointHoverBorderColor: cssVar('--color-surface'),
    pointHoverBorderWidth: 2, tension: 0.25, spanGaps: true };
}
const targetLine = {
  id: 'targetLine',
  afterDatasetsDraw(chart, args, opts) {
    if (!opts || opts.value == null) return;
    const { ctx, chartArea, scales } = chart;
    const horiz = opts.axis === 'x';
    const scale = horiz ? scales.x : scales.y;
    const pos = scale.getPixelForValue(opts.value);
    ctx.save();
    ctx.strokeStyle = cssVar('--color-text-muted'); ctx.lineWidth = 1;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    if (horiz) { ctx.moveTo(pos, chartArea.top); ctx.lineTo(pos, chartArea.bottom); }
    else { ctx.moveTo(chartArea.left, pos); ctx.lineTo(chartArea.right, pos); }
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = cssVar('--color-text-muted');
    ctx.font = '10px system-ui, sans-serif';
    if (horiz) { ctx.textAlign = 'left'; ctx.fillText(opts.label, pos + 4, chartArea.top + 10); }
    else { ctx.textAlign = 'right'; ctx.fillText(opts.label, chartArea.right, pos - 4); }
    ctx.restore();
  }
};
Chart.register(targetLine);

function renderCharts() {
  charts.forEach(c => c.destroy()); charts = [];
  const C = [cssVar('--color-series-1'), cssVar('--color-series-2'), cssVar('--color-series-3')];
  const SEV = ['Critical', 'High', 'Medium'];

  charts.push(new Chart(slaChart, { type: 'line',
    data: { labels: DATA.months,
      datasets: SEV.map((s, i) => line({ label: s, data: DATA.sla[s] }, C[i])) },
    options: { ...baseOpts(null, true), plugins: { ...baseOpts(null, true).plugins,
      targetLine: { value: DATA.targets.sla, label: 'target ' + DATA.targets.sla + '%' } } } }));

  charts.push(new Chart(mttrChart, { type: 'line',
    data: { labels: DATA.months,
      datasets: SEV.map((s, i) => line({ label: s, data: DATA.mttr[s] }, C[i])) },
    options: baseOpts('days', false) }));

  const agingBase = baseOpts(null, false, true);
  charts.push(new Chart(agingChart, { type: 'bar',
    data: { labels: DATA.aging.buckets,
      datasets: SEV.map((s, i) => ({ label: s, data: DATA.aging.data[s], backgroundColor: C[i],
        maxBarThickness: 24, borderColor: cssVar('--color-surface'), borderWidth: 1,
        borderRadius: 3, stack: 'a' })) },
    options: { ...agingBase,
      scales: { ...agingBase.scales,
        x: { ...agingBase.scales.x, stacked: true },
        y: { ...agingBase.scales.y, stacked: true } } } }));

  charts.push(new Chart(phishChart, { type: 'line',
    data: { labels: DATA.phishing.labels,
      datasets: [ line({ label: 'Click rate', data: DATA.phishing.click }, cssVar('--color-chart-alert')),
                  line({ label: 'Report rate', data: DATA.phishing.report }, cssVar('--color-chart-positive')) ] },
    options: { ...baseOpts('%', false), plugins: { ...baseOpts('%', false).plugins,
      targetLine: { value: DATA.targets.click, label: 'click target ≤ ' + DATA.targets.click + '%' } } } }));

  charts.push(new Chart(patchChart, { type: 'bar',
    data: { labels: DATA.patch.labels,
      datasets: [{ label: 'Median days', data: DATA.patch.values, backgroundColor: cssVar('--color-chart-primary'),
        maxBarThickness: 20, borderRadius: { topRight: 4, bottomRight: 4 }, borderSkipped: 'start' }] },
    options: { ...baseOpts(null, false), indexAxis: 'y',
      plugins: { ...baseOpts(null, false).plugins, legend: { display: false },
        targetLine: { value: DATA.targets.patch, label: 'target ' + DATA.targets.patch + 'd', axis: 'x' } },
      scales: { x: { grid: { color: cssVar('--color-grid') }, border: { display: false },
                     ticks: { color: cssVar('--color-text-muted'), font: { size: 11 } }, beginAtZero: true,
                     title: { display: true, text: 'days', color: cssVar('--color-text-muted'), font: { size: 11 } } },
                y: { grid: { display: false }, border: { color: cssVar('--color-grid') },
                     ticks: { color: cssVar('--color-text-secondary'), font: { size: 12 } } } } } }));
}
function renderAll() { renderHeat(); renderCharts(); }
renderAll();

/* ---------- optional live-API interactive layer & assistant drawer ---------- */
(function initLiveMode() {
  if (!location.protocol.startsWith('http')) return;
  const liveBar = document.getElementById('liveBar');
  const fab = document.getElementById('assistantFab');
  const drawer = document.getElementById('assistantDrawer');
  const closeBtn = document.getElementById('assistantClose');
  const form = document.getElementById('assistantForm');
  const input = document.getElementById('assistantInput');
  const out = document.getElementById('assistantOut');
  const cites = document.getElementById('assistantCitations');
  if (!fab || !drawer) return;

  function makeTable(headers, rows, scoreColIdx) {
    const tbl = document.createElement('table');
    const thead = document.createElement('thead');
    const hr = document.createElement('tr');
    headers.forEach(h => { const th = document.createElement('th'); th.textContent = h; hr.appendChild(th); });
    thead.appendChild(hr); tbl.appendChild(thead);
    const tbody = document.createElement('tbody');
    rows.forEach(row => {
      const tr = document.createElement('tr');
      row.forEach((val, idx) => {
        const td = document.createElement('td');
        if (idx === scoreColIdx) {
          const sp = document.createElement('span');
          const n = Math.max(1, Math.min(25, Math.round(Number(val) || 1)));
          sp.className = 'score s' + n;
          sp.textContent = String(val);
          td.appendChild(sp);
        } else {
          td.textContent = val == null ? '' : String(val);
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    tbl.appendChild(tbody);
    return tbl;
  }

  function renderTilesLive(k) {
    const grid = document.getElementById('tilesGrid');
    if (!grid) return;
    const statusMeta = { good: ['\u2713', 'On target'], warn: ['!', 'Attention'], bad: ['\u2717', 'Off target'] };
    const defs = [
      ['Findings remediated within SLA', Math.round(k.sla_now) + '%', k.sla_now - k.sla_prev, 'pp vs previous quarter', true, 'sla_pct', 'target ≥ 90%'],
      ['Mean time to remediate (High)', Math.round(k.mttr_high_now) + ' days', k.mttr_high_now - k.mttr_high_prev, 'days vs previous quarter', false, 'mttr_high', 'target ≤ 30 days'],
      ['Phishing click rate', Math.round(k.click_now) + '%', k.click_now - k.click_prev, 'pp vs 3 months ago', false, 'phish_click', 'target ≤ 10%'],
      ['Median patch latency', k.plat_now + ' days', k.plat_now - k.plat_prev, 'days vs previous quarter', false, 'patch_latency', 'target ≤ 14 days'],
    ];
    grid.replaceChildren();
    defs.forEach(([label, val, delta, unit, upGood, key, tgt]) => {
      const tile = document.createElement('div'); tile.className = 'tile';
      const d1 = document.createElement('div'); d1.className = 'tile-label'; d1.textContent = label;
      const d2 = document.createElement('div'); d2.className = 'tile-value'; d2.textContent = val;
      const good = delta !== 0 ? ((delta <= 0) !== upGood) : true;
      const sign = delta > 0 ? '+' : delta < 0 ? '\u2212' : '\u00b1';
      const d3 = document.createElement('div'); d3.className = 'tile-delta ' + (good ? 'good' : 'bad');
      d3.textContent = `${sign}${Math.abs(delta).toFixed(0)} ${unit}`;
      const st = (k.tile_statuses && k.tile_statuses[key]) || 'warn';
      const [ic, word] = statusMeta[st] || statusMeta.warn;
      const d4 = document.createElement('div'); d4.className = 'tile-status st-' + st;
      const sp = document.createElement('span'); sp.className = 'st-ic'; sp.textContent = ic;
      d4.appendChild(sp); d4.appendChild(document.createTextNode(` ${word} · ${tgt}`));
      tile.append(d1, d2, d3, d4);
      grid.appendChild(tile);
    });
  }

  async function refreshFromApi() {
    const [kResp, rResp] = await Promise.all([fetch('/api/kpis'), fetch('/api/risks')]);
    if (!kResp.ok || !rResp.ok) return;
    const k = await kResp.json();
    const risks = await rResp.json();
    DATA = k.payload;
    const sumEl = document.getElementById('summaryCard');
    if (sumEl) sumEl.textContent = k.summary;
    const subEl = document.getElementById('dashSub');
    if (subEl) subEl.textContent = `Example Corp · reporting period ${k.period_label} · live as of ${k.as_of_date}`;
    renderTilesLive(k);
    renderAll();
    const top5Box = document.getElementById('top5Box');
    if (top5Box) {
      top5Box.replaceChildren(makeTable(
        ['ID', 'Asset', 'Threat', 'Owner', 'Treatment', 'Residual'],
        risks.slice(0, 5).map(r => [r.id, r.asset, r.threat, r.owner, r.treatment, r.residual_score]),
        5
      ));
    }
    const regBox = document.getElementById('registerBox');
    if (regBox) {
      regBox.replaceChildren(makeTable(
        ['ID', 'Asset', 'Threat', 'ISO 27001', 'L', 'I', 'Inherent', 'Treatment', 'Residual', 'Owner', 'Status'],
        risks.map(r => [r.id, r.asset, r.threat, r.iso_ref, r.likelihood, r.impact, r.inherent_score, r.treatment, r.residual_score, r.owner, r.status]),
        -1
      ));
    }
    const regCnt = document.getElementById('registerCount');
    if (regCnt) regCnt.textContent = String(risks.length);
  }

  const SAMPLES = {
    splunk: JSON.stringify([{ notable_id: 'SPL-LIVE-1', rule_name: 'Brute Force Detected', rule_description: 'Repeated SSH failures on VPN', risk_score: 85, src_ip: '192.168.10.45', _time: '2026-10-15T10:00:00Z', host: 'VPN gateway', owner: 'CISO' }], null, 2),
    sentinel: JSON.stringify([{ SystemAlertId: 'SEN-LIVE-1', AlertName: 'Impossible Travel', Description: 'Concurrent logins from 2 regions', Severity: 'High', IPAddress: '198.51.100.24', TimeGenerated: '2026-10-16T09:00:00Z', CompromisedEntity: 'Active Directory', Owner: 'Head of IT' }], null, 2),
    qradar: JSON.stringify([{ offense_id: 9001, offense_type: 'Exploit Attempt', magnitude: 9, sourceip: '203.0.113.55', start_time: '2026-10-17T08:00:00Z', asset: 'Public REST API', description: 'RCE exploit attempt detected', assigned_to: 'Engineering Lead' }], null, 2),
    syslog: '<131>1 2026-10-18T11:15:00Z vpn-gw-01 sshd 4120 AUTH-LIVE - Failed password for admin from 203.0.113.19 to 10.0.0.1\\n<134>1 2026-10-18T12:00:00Z fw-01 CEF - - - CEF:0|PaloAlto|PAN-OS|10.2|CEF-LIVE-1|SQL Injection|9|src=198.51.100.77 dhost=Customer web portal rt=2026-10-18T12:00:00Z msg=Blocked SQLi payload',
    json: JSON.stringify([{ event_id: 'JSON-LIVE-1', source: 'CrowdStrike', event_type: 'Malware', severity: 'Critical', src_ip: '10.0.0.15', timestamp: '2026-10-19T10:00:00Z', asset: 'Employee endpoints', description: 'Suspicious PowerShell execution', risk_score: 92, owner: 'IT Operations Lead' }], null, 2),
  };

  fetch('/api/health').then(r => r.ok ? r.json() : null).then(data => {
    if (!data || data.status !== 'ok') return;
    if (liveBar) liveBar.hidden = false;
    fab.hidden = false;
    refreshFromApi().catch(() => {});
  }).catch(() => {});

  document.querySelectorAll('[data-close]').forEach(btn => {
    btn.addEventListener('click', () => { const m = document.getElementById(btn.dataset.close); if (m) m.hidden = true; });
  });

  const btnAddRisk = document.getElementById('btnAddRisk');
  const riskModal = document.getElementById('riskModal');
  const riskForm = document.getElementById('riskForm');
  const riskMsg = document.getElementById('riskMsg');
  if (btnAddRisk && riskModal) btnAddRisk.addEventListener('click', () => { riskMsg.textContent = ''; riskModal.hidden = false; });
  if (riskForm) riskForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    riskMsg.textContent = 'Saving...';
    const payload = {
      id: document.getElementById('rfId').value.trim(),
      iso_ref: document.getElementById('rfIso').value.trim(),
      asset: document.getElementById('rfAsset').value.trim(),
      owner: document.getElementById('rfOwner').value.trim(),
      threat: document.getElementById('rfThreat').value.trim(),
      controls: document.getElementById('rfControls').value.trim(),
      likelihood: Number(document.getElementById('rfLik').value),
      impact: Number(document.getElementById('rfImp').value),
      residual_likelihood: Number(document.getElementById('rfRLik').value),
      residual_impact: Number(document.getElementById('rfRImp').value),
      treatment: document.getElementById('rfTreat').value,
      status: document.getElementById('rfStatus').value,
    };
    try {
      const resp = await fetch('/api/risks', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
      const body = await resp.json();
      if (!resp.ok) { riskMsg.textContent = JSON.stringify(body.detail || body); return; }
      riskMsg.textContent = `Saved ${body.id} (residual ${body.residual_score} · ${body.residual_band}).`;
      await refreshFromApi();
    } catch (err) { riskMsg.textContent = 'Failed to save risk.'; }
  });

  const btnIngest = document.getElementById('btnIngest');
  const ingestModal = document.getElementById('ingestModal');
  const ingSource = document.getElementById('ingSource');
  const ingPayload = document.getElementById('ingPayload');
  const ingestMsg = document.getElementById('ingestMsg');
  const btnLoadSample = document.getElementById('btnLoadSample');
  const ingestForm = document.getElementById('ingestForm');
  if (btnLoadSample) btnLoadSample.addEventListener('click', () => { ingPayload.value = SAMPLES[ingSource.value] || ''; });
  if (btnIngest && ingestModal) btnIngest.addEventListener('click', () => {
    ingestMsg.textContent = '';
    if (!ingPayload.value.trim()) ingPayload.value = SAMPLES[ingSource.value] || '';
    ingestModal.hidden = false;
  });
  if (ingSource) ingSource.addEventListener('change', () => { ingPayload.value = SAMPLES[ingSource.value] || ''; });
  if (ingestForm) ingestForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    ingestMsg.textContent = 'Ingesting & normalizing...';
    const src = ingSource.value;
    let bodyObj;
    try {
      bodyObj = src === 'syslog'
        ? { lines: ingPayload.value.split('\\n').map(l => l.trim()).filter(Boolean) }
        : { records: JSON.parse(ingPayload.value) };
    } catch (err) { ingestMsg.textContent = 'Invalid JSON payload: ' + err.message; return; }
    try {
      const resp = await fetch('/api/ingest/' + encodeURIComponent(src), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(bodyObj) });
      const res = await resp.json();
      if (!resp.ok) { ingestMsg.textContent = res.detail || 'Ingestion failed.'; return; }
      ingestMsg.textContent = `Ingested (${res.source}): raw=${res.raw_count}, valid=${res.valid_count}, deduped=${res.deduplicated_count}, rejected=${res.rejected_count}.`;
      await refreshFromApi();
    } catch (err) { ingestMsg.textContent = 'Ingestion request failed.'; }
  });

  const btnInsights = document.getElementById('btnInsights');
  const insightsModal = document.getElementById('insightsModal');
  const insightsBody = document.getElementById('insightsBody');
  if (btnInsights && insightsModal) btnInsights.addEventListener('click', async () => {
    insightsModal.hidden = false;
    insightsBody.textContent = 'Generating insights & incident summary...';
    try {
      const [iResp, sResp] = await Promise.all([
        fetch('/api/ai/insights'),
        fetch('/api/ai/summarize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })
      ]);
      const ins = await iResp.json();
      const sum = await sResp.json();
      insightsBody.replaceChildren();
      const addSection = (title, lines) => {
        const div = document.createElement('div'); div.className = 'insight-item';
        const b = document.createElement('strong'); b.textContent = title; div.appendChild(b);
        lines.forEach(t => { const p = document.createElement('div'); p.textContent = t; div.appendChild(p); });
        insightsBody.appendChild(div);
      };
      addSection(`Executive Narrative (${ins.mode})`, [ins.executive_narrative]);
      addSection('KPI Trends', ins.trend_explanations || []);
      addSection('ISO 27001 Remediation Recommendations', (ins.recommendations || []).map(r => `[${r.risk_id} · ${r.iso_ref}] ${r.action}`));
      addSection(`Incident Summary (${sum.mode})`, [sum.headline, sum.potential_business_impact]);
    } catch (err) { insightsBody.textContent = 'Failed to load insights.'; }
  });

  const btnRefresh = document.getElementById('btnRefresh');
  if (btnRefresh) btnRefresh.addEventListener('click', () => { refreshFromApi().catch(() => {}); });

  fab.addEventListener('click', () => {
    const open = drawer.hidden;
    drawer.hidden = !open;
    fab.setAttribute('aria-expanded', String(open));
    if (open) input.focus();
  });
  closeBtn.addEventListener('click', () => {
    drawer.hidden = true;
    fab.setAttribute('aria-expanded', 'false');
  });
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q) return;
    out.textContent = 'Querying dashboard...';
    cites.replaceChildren();
    try {
      const resp = await fetch('/api/assistant/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q })
      });
      const body = await resp.json();
      if (!resp.ok) { out.textContent = body.detail || 'Query failed.'; return; }
      out.textContent = body.answer || 'No results.';
      (body.cited_ids || []).forEach(id => {
        const tag = document.createElement('span');
        tag.textContent = id;
        cites.appendChild(tag);
      });
    } catch (err) {
      out.textContent = 'Assistant unavailable.';
    }
  });
})();
</script>
</body>
</html>
"""

def render_dashboard_html(metrics: dict[str, Any]) -> str:
    """Render the self-contained dashboard HTML string from computed metrics."""
    sla_now = metrics["sla_now"]
    sla_prev = metrics["sla_prev"]
    mttr_high_now = metrics["mttr_high_now"]
    mttr_high_prev = metrics["mttr_high_prev"]
    click_now = metrics["click_now"]
    click_prev = metrics["click_prev"]
    plat_now = metrics["plat_now"]
    plat_prev = metrics["plat_prev"]
    month_labels = metrics["month_labels"]
    sla_by_sev = metrics["sla_by_sev"]
    mttr_by_sev = metrics["mttr_by_sev"]
    aging = metrics["aging"]
    payload = metrics["payload"]
    top5 = metrics["top5"]
    sorted_risks = metrics["sorted_risks"]

    tiles = [
        ("Findings remediated within SLA", f"{sla_now:.0f}%", sla_now - sla_prev, "pp vs previous quarter", True, "sla_pct", sla_now),
        ("Mean time to remediate (High)", f"{mttr_high_now:.0f} days", mttr_high_now - mttr_high_prev, "days vs previous quarter", False, "mttr_high", mttr_high_now),
        ("Phishing click rate", f"{click_now:.0f}%", click_now - click_prev, "pp vs 3 months ago", False, "phish_click", click_now),
        ("Median patch latency", f"{plat_now} days", plat_now - plat_prev, "days vs previous quarter", False, "patch_latency", plat_now),
    ]
    tiles_html = "".join(tile_html(*t) for t in tiles)

    def _score_badge(val: Any) -> SafeHtml:
        try:
            cls_num = max(1, min(25, int(round(float(val)))))
        except (TypeError, ValueError):
            cls_num = 1
        return SafeHtml(f'<span class="score s{cls_num}">{html_lib.escape(str(val), quote=True)}</span>')

    top5_html = table_html(
        ["ID", "Asset", "Threat", "Owner", "Treatment", "Residual"],
        [[r["id"], r["asset"], r["threat"], r["owner"], r["treatment"], _score_badge(r["residual_score"])]
         for _, r in top5.iterrows()],
    )
    register_html = table_html(
        ["ID", "Asset", "Threat", "ISO 27001", "L", "I", "Inherent", "Treatment", "Residual", "Owner", "Status"],
        [[r["id"], r["asset"], r["threat"], r["iso_ref"], r["likelihood"], r["impact"], r["inherent_score"],
          r["treatment"], r["residual_score"], r["owner"], r["status"]] for _, r in sorted_risks.iterrows()],
    )

    sla_table = data_table(
        ["Month"] + SEVERITIES,
        [[month_labels[i]] + [sla_by_sev[s][i] if sla_by_sev[s][i] is not None else "–" for s in SEVERITIES]
         for i in range(len(month_labels))],
    )
    mttr_table = data_table(
        ["Month"] + SEVERITIES,
        [[month_labels[i]] + [mttr_by_sev[s][i] if mttr_by_sev[s][i] is not None else "–" for s in SEVERITIES]
         for i in range(len(month_labels))],
    )
    aging_table = data_table(
        ["Age"] + SEVERITIES,
        [[b] + [aging[s][i] for s in SEVERITIES] for i, b in enumerate(AGE_BUCKETS)],
    )
    phish_table = data_table(
        ["Campaign", "Click rate %", "Report rate %"],
        [[payload["phishing"]["labels"][i], payload["phishing"]["click"][i], payload["phishing"]["report"][i]]
         for i in range(len(payload["phishing"]["labels"]))],
    )
    patch_table = data_table(
        ["Asset class", "Median latency (days)"],
        list(zip(payload["patch"]["labels"], payload["patch"]["values"])),
    )

    chartjs = (ROOT / "vendor/chart.umd.js").read_text()
    return (
        HTML
        .replace("__FONT_LINKS__", FONT_LINKS_HTML)
        .replace("__PRE_PAINT__", PRE_PAINT_THEME_SCRIPT)
        .replace("__SHARED_THEME_CSS__", SHARED_THEME_CSS)
        .replace("__TOPBAR__", render_topbar("./dashboard.html"))
        .replace("__THEME_TOGGLE_JS__", render_theme_toggle_js("renderAll();"))
        .replace("__CHARTJS__", chartjs)
        .replace("__PAYLOAD__", safe_json_for_script(payload))
        .replace("__SUMMARY__", html_lib.escape(metrics["summary"]))
        .replace("__TILES__", tiles_html)
        .replace("__TOP5__", top5_html)
        .replace("__SLA_TABLE__", sla_table)
        .replace("__MTTR_TABLE__", mttr_table)
        .replace("__AGING_TABLE__", aging_table)
        .replace("__PHISH_TABLE__", phish_table)
        .replace("__PATCH_TABLE__", patch_table)
        .replace("__REGISTER__", register_html)
        .replace("__NRISKS__", str(metrics["n_risks"]))
        .replace("__PERIOD__", html_lib.escape(metrics["period_label"]))
        .replace("__TODAY__", metrics["as_of_date"].isoformat())
    )


def build(
    data_dir: Path | str | None = None,
    out_path: Path | str | None = None,
    as_of_date: date | None = None,
    *,
    with_ai: bool = False,
    ai_provider: Any = None,
) -> Path:
    """Compute metrics from CSVs/DB and write the rendered dashboard HTML."""
    metrics = load_and_compute(data_dir or (ROOT / "data"), as_of_date=as_of_date)
    if with_ai:
        from ai import generate_risk_insights

        top_risks = metrics["top5"].to_dict(orient="records") if not metrics["top5"].empty else []
        insights = generate_risk_insights(metrics, top_risks, provider=ai_provider)
        metrics["summary"] = insights.executive_narrative
    rendered = render_dashboard_html(metrics)
    target = Path(out_path) if out_path else (DIST / "dashboard.html")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered)
    print(f"{target.relative_to(ROOT) if target.is_relative_to(ROOT) else target} written ({len(rendered)//1024} KB)")
    print("Summary:", metrics["summary"])
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the static rskd HTML dashboard.")
    parser.add_argument(
        "--with-ai",
        action="store_true",
        help="Opt-in: enrich the executive summary using the configured AI provider (falls back cleanly if disabled).",
    )
    cli_args = parser.parse_args()
    build(with_ai=cli_args.with_ai)

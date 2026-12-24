#!/usr/bin/env python3
"""Render the Technical Architecture & Engineering page
(dist/architecture.html and docs/architecture.html).

Verifies documented repository files exist at build time so documentation
stays strictly aligned with the actual codebase.
"""
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DOCS = ROOT / "docs"
DIST.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

DOCUMENTED_PATHS = [
    ("generate_data.py", "Deterministic synthetic data seeder (seed 20261108) writing 12 months of CSV datasets into data/."),
    ("kpis.py", "Shared KPI rules engine: SLA_DAYS, AGE_BUCKETS, TARGETS, age_bucket(), risk_band(), and tile_status()."),
    ("build_dashboard.py", "Loads data/*.csv with pandas, computes rolling KPIs and heatmap counts, inlines Chart.js, and writes dist/dashboard.html."),
    ("build_landing.py", "Builds the RiskOps product landing page (dist/index.html, docs/index.html) with live CSV preview metrics."),
    ("build_docs.py", "Builds the interactive Cybersecurity Knowledge Center (dist/docs.html, docs/docs.html) from docs_content.py."),
    ("build_methodology.py", "Builds the Interactive Risk Methodology page (dist/methodology.html, docs/methodology.html) using kpis.risk_band()."),
    ("build_architecture.py", "Builds this Technical Architecture & Engineering page (dist/architecture.html, docs/architecture.html)."),
    ("requirements.txt", "Runtime Python dependency specification (pandas>=2.0)."),
    ("data/", "Schema-documented flat CSV files: risks.csv, findings.csv, phishing.csv, patching.csv."),
    ("vendor/chart.umd.js", "Vendored Chart.js v4.4.1 library inlined directly into dist/dashboard.html for offline rendering."),
    ("dist/", "Generated self-contained HTML build artifacts (dashboard.html, index.html, docs.html, methodology.html, architecture.html)."),
    ("docs/", "GitHub Pages publication mirror of generated HTML files and reference screenshots."),
    ("tests/", "Pytest automated test suite validating KPI rules (test_kpis.py) and generated pages."),
    (".github/workflows/ci.yml", "GitHub Actions CI pipeline running pytest, data generation, static builds, and HTML sanity checks."),
]


def verify_documented_paths():
    """Verify every documented file or directory actually exists in the repository."""
    missing = [rel for rel, _desc in DOCUMENTED_PATHS if not (ROOT / rel).exists()]
    if missing:
        raise FileNotFoundError(f"Documented paths missing from repository: {missing}")
    return DOCUMENTED_PATHS


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Architecture &amp; Engineering – RiskOps</title>
<meta name="description" content="Technical architecture of RiskOps: system overview, CSV-to-HTML data pipeline, verified project structure, KPI calculation engine, technology stack, pytest testing architecture, and planned future evolution.">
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
  --color-warning: #f59e0b;
  --color-success: #4f6d2c;
  --color-success-bg: #e0edc3;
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
    --color-warning: #f59e0b;
    --color-success: #c0f75b;
    --color-success-bg: rgba(192, 247, 91, 0.16);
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
  --color-warning: #f59e0b;
  --color-success: #c0f75b;
  --color-success-bg: rgba(192, 247, 91, 0.16);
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
a:focus-visible, button:focus-visible, summary:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12.6px;
  background: var(--color-surface-elevated);
  padding: 1px 5px;
  border-radius: 4px;
}

/* Topbar */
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

/* Header & section nav */
.hero { padding: 36px 0 24px; border-bottom: 1px solid var(--color-border); }
.eyebrow {
  display: inline-block; padding: 3px 10px; border-radius: 999px;
  background: var(--color-accent-tint); color: var(--color-primary);
  border: 1px solid var(--color-border); font-size: 12px; font-weight: 600; margin-bottom: 10px;
}
.hero h1 { font-size: clamp(26px, 3.2vw, 36px); line-height: 1.15; margin: 0 0 8px; letter-spacing: -0.02em; }
.hero p { margin: 0 0 16px; max-width: 760px; color: var(--color-text-secondary); font-size: 15px; }
.subnav { display: flex; flex-wrap: wrap; gap: 8px; }
.subnav a {
  text-decoration: none; font-size: 12.5px; font-weight: 600; padding: 5px 11px;
  border-radius: 999px; background: var(--color-surface); border: 1px solid var(--color-border);
  color: var(--color-text-secondary);
}
.subnav a:hover { background: var(--color-accent-tint); color: var(--color-primary); border-color: var(--color-primary); }

section { padding: 36px 0; border-bottom: 1px solid var(--color-border); scroll-margin-top: 64px; }
.sec-head { margin-bottom: 18px; max-width: 780px; }
.sec-head h2 { font-size: 21px; margin: 0 0 6px; letter-spacing: -0.015em; }
.sec-head p { margin: 0; color: var(--color-text-secondary); font-size: 14px; }

.card {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 18px;
}
.card h3 { font-size: 15px; margin: 0 0 6px; }
.card p { margin: 0; color: var(--color-text-secondary); font-size: 13.5px; }
.grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.grid-5 { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }

/* SVG Architecture Diagram */
.diagram-box {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 18px; overflow-x: auto;
}
.diagram-box svg { width: 100%; min-width: 720px; height: auto; display: block; }

/* Pipeline */
.pipe-step {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 15px; position: relative;
}
.pipe-num {
  display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 6px;
  background: var(--color-accent-tint); color: var(--color-primary);
  font-size: 12px; font-weight: 700; margin-bottom: 8px;
}
.pipe-step h3 { font-size: 14px; margin: 0 0 5px; }
.pipe-step p { font-size: 12.8px; color: var(--color-text-secondary); margin: 0 0 8px; }
.pipe-io { font-size: 11.5px; color: var(--color-text-muted); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }

/* Directory Tree + File Inspector */
.tree-layout { display: grid; grid-template-columns: 0.95fr 1.05fr; gap: 16px; align-items: start; }
.tree-pre {
  margin: 0; padding: 16px; border-radius: 10px;
  background: var(--color-surface); border: 1px solid var(--color-border);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px;
  line-height: 1.65; overflow-x: auto; color: var(--color-text-primary);
}
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th {
  text-align: left; padding: 8px 10px; background: var(--color-surface-elevated);
  border-bottom: 1px solid var(--color-grid); color: var(--color-text-primary);
}
td {
  padding: 7px 10px; border-bottom: 1px solid var(--color-grid);
  color: var(--color-text-secondary); vertical-align: top;
}
tbody tr:hover { background: var(--color-surface-hover); }

pre.cmd {
  margin: 10px 0 0; padding: 12px 14px; border-radius: 8px;
  background: var(--color-background); border: 1px solid var(--color-border);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px;
  overflow-x: auto; color: var(--color-text-primary);
}

/* Badges & Planned Banner */
.badge {
  display: inline-block; font-size: 11px; font-weight: 600;
  padding: 2px 8px; border-radius: 999px; border: 1px solid var(--color-border);
}
.badge-live {
  background: var(--color-secondary); color: var(--color-on-secondary); border-color: var(--color-border-strong);
}
.badge-planned {
  background: var(--color-surface-elevated); color: var(--color-text-muted);
}
.planned-banner {
  background: var(--color-surface-elevated); border: 1px solid var(--color-border);
  border-left: 4px solid var(--color-primary); border-radius: 0 8px 8px 0;
  padding: 12px 16px; margin-bottom: 16px; font-size: 13.5px; color: var(--color-text-secondary);
}

footer { padding: 28px 0 40px; color: var(--color-text-muted); font-size: 13px; }
.footer-row { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.footer-row a { text-decoration: none; color: var(--color-text-secondary); margin-left: 14px; }
.footer-row a:hover { color: var(--color-primary); }

@media (max-width: 960px) {
  .grid-5 { grid-template-columns: repeat(2, 1fr); }
  .grid-3 { grid-template-columns: repeat(2, 1fr); }
  .tree-layout, .grid-2 { grid-template-columns: 1fr; }
}
@media (max-width: 600px) {
  .grid-5, .grid-3 { grid-template-columns: 1fr; }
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
      <a href="./methodology.html">Methodology</a>
      <a href="./architecture.html" class="current" aria-current="page">Architecture</a>
      <a href="./playground.html">Playground</a>
    </nav>
    <button id="themeBtn" type="button" aria-label="Toggle color theme">Toggle theme</button>
  </div>
</header>

<main>
  <div class="hero">
    <div class="wrap">
      <span class="eyebrow">Static Python Pipeline · Zero External Runtime Dependencies</span>
      <h1>Technical Architecture &amp; Engineering</h1>
      <p>
        How RiskOps is structured, how CSV security records flow through Python processing and unit-tested
        KPI rules into self-contained HTML visualizations, and how the architecture can evolve cleanly over time.
      </p>
      <nav class="subnav" aria-label="Architecture sections">
        <a href="#system-overview">1. System Overview</a>
        <a href="#data-flow">2. Data Flow</a>
        <a href="#project-structure">3. Project Structure</a>
        <a href="#kpi-engine">4. KPI Engine</a>
        <a href="#tech-stack">5. Tech Stack</a>
        <a href="#testing">6. Testing Architecture</a>
        <a href="#future">7. Future Architecture</a>
      </nav>
    </div>
  </div>

  <!-- 1. System Overview -->
  <section id="system-overview">
    <div class="wrap">
      <div class="sec-head">
        <h2>1. System Overview</h2>
        <p>Every block below represents an actual component present in this repository — no external APIs, databases, or background servers are required.</p>
      </div>
      <div class="diagram-box">
        <svg viewBox="0 0 960 280" role="img" aria-label="RiskOps system architecture diagram showing Data Generation, CSV Storage, Python Processing, KPI Calculations, Static HTML Builders, HTML Visualization, and Automated Testing">
          <defs>
            <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--color-primary)" />
            </marker>
          </defs>

          <!-- Top Row: Main Pipeline -->
          <rect x="16" y="26" width="150" height="82" rx="8" fill="var(--color-surface-elevated)" stroke="var(--color-border-strong)" stroke-width="1.5"/>
          <text x="91" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">Data Generation</text>
          <text x="91" y="74" text-anchor="middle" font-size="11" fill="var(--color-text-muted)">generate_data.py</text>
          <text x="91" y="92" text-anchor="middle" font-size="10.5" fill="var(--color-text-secondary)">Seeded 12-mo demo</text>

          <line x1="166" y1="67" x2="202" y2="67" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#arr)"/>

          <rect x="206" y="26" width="150" height="82" rx="8" fill="var(--color-surface-elevated)" stroke="var(--color-border-strong)" stroke-width="1.5"/>
          <text x="281" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">CSV Storage</text>
          <text x="281" y="74" text-anchor="middle" font-size="11" fill="var(--color-text-muted)">data/*.csv</text>
          <text x="281" y="92" text-anchor="middle" font-size="10.5" fill="var(--color-text-secondary)">4 flat schema files</text>

          <line x1="356" y1="67" x2="392" y2="67" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#arr)"/>

          <rect x="396" y="26" width="166" height="82" rx="8" fill="var(--color-accent-tint)" stroke="var(--color-primary)" stroke-width="1.8"/>
          <text x="479" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">Python Processing</text>
          <text x="479" y="74" text-anchor="middle" font-size="11" fill="var(--color-primary)">pandas + build_*.py</text>
          <text x="479" y="92" text-anchor="middle" font-size="10.5" fill="var(--color-text-secondary)">Rolling windows &amp; JSON</text>

          <line x1="562" y1="67" x2="598" y2="67" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#arr)"/>

          <rect x="602" y="26" width="156" height="82" rx="8" fill="var(--color-surface-elevated)" stroke="var(--color-border-strong)" stroke-width="1.5"/>
          <text x="680" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">HTML Generation</text>
          <text x="680" y="74" text-anchor="middle" font-size="11" fill="var(--color-text-muted)">dist/*.html · docs/</text>
          <text x="680" y="92" text-anchor="middle" font-size="10.5" fill="var(--color-text-secondary)">Inlined Chart.js 4.4.1</text>

          <line x1="758" y1="67" x2="794" y2="67" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#arr)"/>

          <rect x="798" y="26" width="146" height="82" rx="8" fill="var(--color-secondary)" stroke="var(--color-border-strong)" stroke-width="1.5"/>
          <text x="871" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-on-secondary)">Browser UI</text>
          <text x="871" y="74" text-anchor="middle" font-size="11" fill="var(--color-on-secondary)">HTML5 · CSS3 · JS</text>
          <text x="871" y="92" text-anchor="middle" font-size="10.5" fill="var(--color-on-secondary)">Offline / GitHub Pages</text>

          <!-- Bottom Row: Shared KPI Engine & Automated Testing -->
          <rect x="396" y="168" width="166" height="82" rx="8" fill="var(--color-accent-tint)" stroke="var(--color-primary)" stroke-width="1.8"/>
          <text x="479" y="196" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">KPI Calculations</text>
          <text x="479" y="216" text-anchor="middle" font-size="11" fill="var(--color-primary)">kpis.py</text>
          <text x="479" y="234" text-anchor="middle" font-size="10.5" fill="var(--color-text-secondary)">SLAs, bands &amp; targets</text>

          <line x1="479" y1="168" x2="479" y2="112" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#arr)"/>

          <rect x="602" y="168" width="190" height="82" rx="8" fill="var(--color-surface-elevated)" stroke="var(--color-border-strong)" stroke-width="1.5"/>
          <text x="697" y="196" text-anchor="middle" font-size="13" font-weight="700" fill="var(--color-text-primary)">Automated Testing &amp; CI</text>
          <text x="697" y="216" text-anchor="middle" font-size="11" fill="var(--color-text-muted)">pytest (tests/) · ci.yml</text>
          <text x="697" y="234" text-anchor="middle" font-size="10.5" fill="var(--color-text-secondary)">Validates rules &amp; HTML</text>

          <line x1="602" y1="209" x2="566" y2="209" stroke="var(--color-primary)" stroke-width="2" marker-end="url(#arr)"/>
          <line x1="680" y1="168" x2="680" y2="112" stroke="var(--color-primary)" stroke-width="1.6" stroke-dasharray="4 3" marker-end="url(#arr)"/>
        </svg>
      </div>
    </div>
  </section>

  <!-- 2. Data Flow -->
  <section id="data-flow">
    <div class="wrap">
      <div class="sec-head">
        <h2>2. Data Flow Pipeline</h2>
        <p>How raw security records become an interactive dashboard: <strong>Sample Data → CSV Files → Python Processing → KPI Calculations → HTML Dashboard</strong>.</p>
      </div>
      <div class="grid-5">
        <div class="pipe-step">
          <div class="pipe-num">1</div>
          <h3>Sample Data</h3>
          <p>Generates 12 months of deterministic, improving-program synthetic records (or accepts real organizational exports).</p>
          <div class="pipe-io">generate_data.py</div>
        </div>
        <div class="pipe-step">
          <div class="pipe-num">2</div>
          <h3>CSV Files</h3>
          <p>Stores structured records in four human-readable flat files with documented schemas and ISO 27001 Annex A refs.</p>
          <div class="pipe-io">data/*.csv</div>
        </div>
        <div class="pipe-step">
          <div class="pipe-num">3</div>
          <h3>Python Processing</h3>
          <p>Parses dates with <code>pandas</code>, builds 3-month rolling windows, compares quarters, and aggregates heatmap cells.</p>
          <div class="pipe-io">build_dashboard.py</div>
        </div>
        <div class="pipe-step">
          <div class="pipe-num">4</div>
          <h3>KPI Calculations</h3>
          <p>Applies centralized SLA thresholds, age buckets, 5×5 risk banding, and target evaluation (<code>good</code>/<code>warn</code>/<code>bad</code>).</p>
          <div class="pipe-io">kpis.py</div>
        </div>
        <div class="pipe-step">
          <div class="pipe-num">5</div>
          <h3>HTML Dashboard</h3>
          <p>Serializes metrics to JSON, inlines Chart.js v4.4.1, and renders a standalone HTML file with tables and theme toggle.</p>
          <div class="pipe-io">dist/dashboard.html</div>
        </div>
      </div>
    </div>
  </section>

  <!-- 3. Project Structure -->
  <section id="project-structure">
    <div class="wrap">
      <div class="sec-head">
        <h2>3. Project Structure</h2>
        <p>Verified directory layout and responsibilities of key source, data, test, and build artifacts.</p>
      </div>
      <div class="tree-layout">
        <pre class="tree-pre">risk-kpi-dashboard/
├── .github/workflows/ci.yml
├── data/
│   ├── risks.csv
│   ├── findings.csv
│   ├── phishing.csv
│   └── patching.csv
├── dist/
│   ├── index.html
│   ├── dashboard.html
│   ├── docs.html
│   ├── methodology.html
│   └── architecture.html
├── docs/
│   ├── index.html · dashboard.html · docs.html
│   ├── methodology.html · architecture.html
│   └── screenshot-light.png · screenshot-dark.png
├── tests/
│   ├── test_kpis.py
│   ├── test_landing.py
│   ├── test_docs.py
│   ├── test_methodology.py
│   └── test_architecture.py
├── vendor/
│   └── chart.umd.js
├── kpis.py
├── generate_data.py
├── build_dashboard.py
├── build_landing.py
├── docs_content.py
├── build_docs.py
├── build_methodology.py
├── build_architecture.py
├── METHODOLOGY.md
├── README.md
└── requirements.txt</pre>
        <div class="card" style="padding:0;overflow-x:auto">
          <table>
            <thead>
              <tr><th>Path</th><th>Purpose</th></tr>
            </thead>
            <tbody>
              __PATH_ROWS__
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- 4. KPI Calculation Engine -->
  <section id="kpi-engine">
    <div class="wrap">
      <div class="sec-head">
        <h2>4. KPI Calculation Engine</h2>
        <p>Business rules are isolated in <code>kpis.py</code> and consumed by <code>build_dashboard.py</code>, <code>build_landing.py</code>, <code>docs_content.py</code>, and <code>build_methodology.py</code>.</p>
      </div>
      <div class="grid-2">
        <div class="card">
          <h3>Input Records &amp; Processing</h3>
          <p><code>build_dashboard.py</code> ingests four CSVs via <code>pandas.read_csv()</code> with typed date parsing (<code>opened</code>, <code>due</code>, <code>closed</code>, <code>campaign_date</code>, <code>patch_released</code>, <code>patch_applied</code>). Findings are grouped into monthly periods and evaluated over 3-month rolling windows (<code>months[max(0, i-2):i+1]</code>) and quarter comparisons (<code>window(df, months[-3:])</code> vs. <code>months[-6:-3]</code>).</p>
        </div>
        <div class="card">
          <h3>Shared Functions in <code>kpis.py</code></h3>
          <p>
            &bull; <code>age_bucket(age_days: int) -&gt; str</code>: Classifies open findings into <code>AGE_BUCKETS</code> (<code>0-30</code>, <code>31-60</code>, <code>61-90</code>, <code>90+ days</code>).<br>
            &bull; <code>risk_band(score: int) -&gt; str</code>: Maps 5×5 scores to <code>Low</code> (1–6), <code>Medium</code> (8–12), or <code>High</code> (15–25).<br>
            &bull; <code>tile_status(kpi: str, value: float) -&gt; str</code>: Evaluates a KPI against <code>TARGETS</code> (<code>direction: "higher"|"lower"</code>) returning <code>"good"</code>, <code>"warn"</code>, or <code>"bad"</code>.
          </p>
        </div>
        <div class="card">
          <h3>Output Metrics &amp; Narrative Generation</h3>
          <p>Computes the executive summary text directly from <code>sla_now</code>, <code>mttr_high_now</code>, <code>click_now</code>, <code>plat_now</code>, and <code>high_risks</code> so prose and charts can never disagree. Emits a JSON <code>payload</code> consumed by Chart.js and the 5×5 heatmap renderer alongside pre-rendered HTML tables (<code>tile_html()</code>, <code>table_html()</code>, <code>data_table()</code>).</p>
        </div>
        <div class="card">
          <h3>Error Handling &amp; Edge Cases</h3>
          <p>
            &bull; Empty rolling windows safely return <code>None</code> (rendered as <code>–</code> in tables and skipped via Chart.js <code>spanGaps: true</code>).<br>
            &bull; Residual score CSS classes clamp to <code>min(25, residual_score)</code>.<br>
            &bull; Synthetic generation uses a fixed seed (<code>20261108</code>) for reproducible builds and CI regression checks.
          </p>
        </div>
      </div>
    </div>
  </section>

  <!-- 5. Technology Stack -->
  <section id="tech-stack">
    <div class="wrap">
      <div class="sec-head">
        <h2>5. Technology Stack</h2>
        <p>Only technologies verified in the repository's source files, dependencies, and CI configuration.</p>
      </div>
      <div class="grid-3">
        <div class="card"><h3>Python 3</h3><p>Core scripting language for KPI rules, data seeding, and static HTML generation (Python 3.12 in CI).</p></div>
        <div class="card"><h3>pandas (&ge; 2.0)</h3><p>Declared in <code>requirements.txt</code>; handles CSV ingestion, date arithmetic, rolling aggregations, and grouping.</p></div>
        <div class="card"><h3>HTML5 &amp; CSS3</h3><p>Semantic markup, responsive CSS Grid layouts, and centralized <code>:root</code> Hackademy color tokens with light/dark modes.</p></div>
        <div class="card"><h3>Vanilla JavaScript</h3><p>Powers theme toggling, heatmap tooltips, documentation search/routing, copy-code buttons, and the risk calculator.</p></div>
        <div class="card"><h3>Chart.js v4.4.1</h3><p>Vendored in <code>vendor/chart.umd.js</code> and inlined into <code>dist/dashboard.html</code> for offline line and bar charts.</p></div>
        <div class="card"><h3>pytest &amp; GitHub Actions</h3><p>Automated unit/build testing under <code>tests/</code> executed on every push and PR via <code>.github/workflows/ci.yml</code>.</p></div>
      </div>
    </div>
  </section>

  <!-- 6. Testing Architecture -->
  <section id="testing">
    <div class="wrap">
      <div class="sec-head">
        <h2>6. Testing Architecture</h2>
        <p>Automated verification protects KPI accuracy and prevents regressions across every generated page.</p>
      </div>
      <div class="grid-2">
        <div class="card">
          <h3>Why Automated Tests Matter Here</h3>
          <p>Cybersecurity dashboards lose executive trust if a threshold change silently misclassifies a High risk as Medium or breaks a KPI status badge. Keeping pure rules in <code>kpis.py</code> allows fast, deterministic unit tests without launching a browser.</p>
          <pre class="cmd">python -m pytest tests/ -q</pre>
        </div>
        <div class="card">
          <h3>What Is Tested &amp; How to Extend</h3>
          <p>
            &bull; <code>tests/test_kpis.py</code>: Verifies <code>SLA_DAYS</code>, <code>age_bucket()</code> boundaries (0, 30, 31, 60, 90, 91), <code>risk_band()</code> edges (1, 6, 8, 12, 15, 25), and <code>tile_status()</code> for higher- and lower-is-better KPIs.<br>
            &bull; Page build tests (<code>test_landing.py</code>, <code>test_docs.py</code>, <code>test_methodology.py</code>, <code>test_architecture.py</code>): Verify CSV metrics, matrix consistency, HTML generation, navigation links, and zero unreplaced placeholders.<br>
            &bull; <strong>Adding tests:</strong> Add pure functions to <code>kpis.py</code> and corresponding <code>test_*</code> functions under <code>tests/</code> before merging any feature branch.
          </p>
        </div>
      </div>
    </div>
  </section>

  <!-- 7. Future Architecture -->
  <section id="future">
    <div class="wrap">
      <div class="sec-head">
        <h2>7. Future Architecture <span class="badge badge-planned" style="margin-left:8px;vertical-align:middle">Planned — Not Yet Implemented</span></h2>
        <p>How RiskOps can scale from a static file-based tool into a multi-user enterprise platform without rewriting core KPI rules.</p>
      </div>
      <div class="planned-banner">
        <strong>Important distinction:</strong> None of the components below exist in the current repository. They represent a planned future evolution path once multi-user live workflows are required.
      </div>
      <div class="grid-3">
        <div class="card">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px"><h3>REST API</h3><span class="badge badge-planned">Planned</span></div>
          <p>Expose CRUD endpoints for risks, findings, and computed KPIs while reusing the existing Python calculation logic in <code>kpis.py</code>.</p>
        </div>
        <div class="card">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px"><h3>PostgreSQL</h3><span class="badge badge-planned">Planned</span></div>
          <p>Replace flat CSV files with normalized relational tables, historical audit logs, and indexed time-series queries for large organizations.</p>
        </div>
        <div class="card">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px"><h3>Authentication</h3><span class="badge badge-planned">Planned</span></div>
          <p>Integrate SSO / OIDC identity verification so risk sign-offs, treatment updates, and audit trails are tied to verified users.</p>
        </div>
        <div class="card">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px"><h3>Role-Based Access Control</h3><span class="badge badge-planned">Planned</span></div>
          <p>Enforce least-privilege permissions separating Security Analysts, Risk Owners, Executive Viewers, and Compliance Auditors.</p>
        </div>
        <div class="card">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px"><h3>Multi-User Support</h3><span class="badge badge-planned">Planned</span></div>
          <p>Support concurrent risk register editing, approval workflows for risk acceptance, and automated review reminders.</p>
        </div>
        <div class="card">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px"><h3>Docker Deployment</h3><span class="badge badge-planned">Planned</span></div>
          <p>Package the API, web UI, and PostgreSQL database into reproducible container images for self-hosted or cloud deployment.</p>
        </div>
      </div>
    </div>
  </section>
</main>

<footer>
  <div class="wrap footer-row">
    <span>RiskOps · Technical Architecture &amp; Engineering · Verified against repository source files</span>
    <div>
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html">Documentation</a>
      <a href="./methodology.html">Methodology</a>
    </div>
  </div>
</footer>

<script>
const root = document.documentElement;
document.getElementById('themeBtn').addEventListener('click', () => {
  const dark = getComputedStyle(root).colorScheme.includes('dark');
  root.dataset.theme = dark ? 'light' : 'dark';
});
</script>
</body>
</html>
"""


def build():
    paths = verify_documented_paths()
    rows_html = "".join(
        f"<tr><td><code>{rel}</code></td><td>{desc}</td></tr>"
        for rel, desc in paths
    )
    html = HTML_TEMPLATE.replace("__PATH_ROWS__", rows_html)
    (DIST / "architecture.html").write_text(html)
    (DOCS / "architecture.html").write_text(html)
    print(f"dist/architecture.html written ({len(html) // 1024} KB)")
    print(f"docs/architecture.html written ({len(html) // 1024} KB)")


if __name__ == "__main__":
    build()

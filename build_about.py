#!/usr/bin/env python3
"""Render the About and Project Information page (dist/about.html and docs/about.html)."""
from pathlib import Path

from site_nav import ISSUES_URL, REPO_URL, render_nav_links

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DOCS = ROOT / "docs"
DIST.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

# Configurable developer profile — update these fields directly to customize.
DEVELOPER_PROFILE = {
    "name": "Devleo05",
    "role": "Repository Maintainer (configurable in build_about.py)",
    "github_url": "https://github.com/Devleo05",
    "repo_url": REPO_URL,
    "bio": (
        "Customize this profile in build_about.py (DEVELOPER_PROFILE) to add your own "
        "background, focus areas, and contact links."
    ),
}


def read_license_summary() -> str:
    """Inspect the root LICENSE file so license information is never invented."""
    lic_path = ROOT / "LICENSE"
    if not lic_path.exists():
        return "No LICENSE file found in repository."
    first_line = lic_path.read_text().splitlines()[0].strip()
    return first_line or "See LICENSE file in repository."


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>About – RiskOps Cybersecurity Risk Intelligence</title>
<meta name="description" content="About RiskOps: project motivation, objectives, implemented capabilities, technology stack, development stages, open-source license, and maintainer information.">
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
  font: 15px/1.65 system-ui, -apple-system, "Segoe UI", sans-serif;
}
a { color: var(--color-primary); }
a:focus-visible, button:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12.8px; background: var(--color-surface-elevated);
  padding: 1px 5px; border-radius: 4px;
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

.wrap { max-width: 960px; margin: 0 auto; padding: 0 20px; }

/* Editorial Header */
.hero { padding: 44px 0 30px; border-bottom: 1px solid var(--color-border); }
.eyebrow {
  display: inline-block; padding: 3px 10px; border-radius: 999px;
  background: var(--color-accent-tint); color: var(--color-primary);
  border: 1px solid var(--color-border); font-size: 12px; font-weight: 600; margin-bottom: 10px;
}
.hero h1 { font-size: clamp(28px, 3.4vw, 38px); line-height: 1.15; margin: 0 0 10px; letter-spacing: -0.025em; }
.hero p { margin: 0; color: var(--color-text-secondary); font-size: 16px; max-width: 740px; }

section { padding: 34px 0; border-bottom: 1px solid var(--color-border); }
section h2 { font-size: 20px; margin: 0 0 12px; letter-spacing: -0.015em; }
section p { margin: 0 0 12px; color: var(--color-text-secondary); }
section p:last-child { margin-bottom: 0; }

.grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.card {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 18px;
}
.card h3 { font-size: 15px; margin: 0 0 6px; }
.card p, .card li { font-size: 13.5px; color: var(--color-text-secondary); }
.card ul { margin: 8px 0 0; padding-left: 18px; }
.card li { margin-bottom: 5px; }

.badge {
  display: inline-block; font-size: 11px; font-weight: 600;
  padding: 2px 8px; border-radius: 999px; border: 1px solid var(--color-border);
}
.b-live { background: var(--color-secondary); color: var(--color-on-secondary); border-color: var(--color-border-strong); }
.b-planned { background: var(--color-surface-elevated); color: var(--color-text-muted); }

/* Timeline */
.journey { list-style: none; margin: 0; padding: 0; border-left: 2px solid var(--color-grid); padding-left: 18px; }
.journey li { position: relative; margin-bottom: 14px; }
.journey li:last-child { margin-bottom: 0; }
.journey li::before {
  content: ""; position: absolute; left: -24px; top: 6px;
  width: 10px; height: 10px; border-radius: 50%;
  background: var(--color-primary); border: 2px solid var(--color-background);
}
.journey strong { color: var(--color-text-primary); }
.journey span { display: block; font-size: 13.5px; color: var(--color-text-secondary); margin-top: 2px; }

/* Buttons & Profile */
.btn-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; }
.btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 8px 14px; border-radius: 8px; font-size: 13.5px; font-weight: 600;
  text-decoration: none; border: 1px solid var(--color-border);
  background: var(--color-surface); color: var(--color-text-primary);
}
.btn:hover { background: var(--color-accent-tint); border-color: var(--color-primary); color: var(--color-primary); }
.btn-primary {
  background: var(--color-secondary); color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}
.btn-primary:hover { background: var(--color-secondary-hover); color: var(--color-on-secondary); }

.profile-card {
  display: flex; align-items: flex-start; gap: 16px; flex-wrap: wrap;
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 20px;
}
.avatar {
  width: 48px; height: 48px; border-radius: 10px; flex-shrink: 0;
  display: grid; place-items: center; font-weight: 800; font-size: 18px;
  background: var(--color-accent-tint); color: var(--color-primary);
  border: 1px solid var(--color-border);
}

footer { padding: 28px 0 40px; color: var(--color-text-muted); font-size: 13px; }
.footer-row { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.footer-row a { text-decoration: none; color: var(--color-text-secondary); margin-left: 14px; }
.footer-row a:hover { color: var(--color-primary); }

@media (max-width: 760px) { .grid-2, .grid-3 { grid-template-columns: 1fr; } }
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
      __NAV_LINKS__
    </nav>
    <button id="themeBtn" type="button" aria-label="Toggle color theme">Toggle theme</button>
  </div>
</header>

<main class="wrap">
  <!-- 1. Project Introduction -->
  <div class="hero">
    <span class="eyebrow">Open-Source Cybersecurity &amp; GRC Project</span>
    <h1>About RiskOps</h1>
    <p>
      RiskOps (<code>risk-kpi-dashboard</code>) is a transparent, file-based cybersecurity risk register
      and KPI reporting platform built to make security risk quantification, remediation tracking, and
      executive reporting accessible without heavy GRC platform overhead.
    </p>
  </div>

  <section id="introduction">
    <h2>1. Project Introduction</h2>
    <p>
      Many organizations struggle to translate technical security findings, patching records, and awareness
      campaigns into clear, decision-ready risk reporting. Spreadsheets quickly become inconsistent, while
      commercial GRC suites can be costly and opaque for small teams and learners.
    </p>
    <p>
      RiskOps addresses this gap by combining plain-text CSV data schemas, a centralized unit-tested Python
      KPI engine (<code>kpis.py</code>), and self-contained HTML visualizations. It is built for
      <strong>security analysts</strong>, <strong>GRC practitioners</strong>, and <strong>cybersecurity learners</strong>
      who want an inspectable, reproducible risk and metrics workflow.
    </p>
  </section>

  <!-- 2. Project Objectives -->
  <section id="objectives">
    <h2>2. Project Objectives</h2>
    <div class="grid-3">
      <div class="card"><h3>Risk Quantification</h3><p>Score inherent and residual cyber risks consistently on a 5×5 likelihood × impact matrix aligned to ISO 27005 and NIST SP 800-30.</p></div>
      <div class="card"><h3>Security KPI Monitoring</h3><p>Track rolling SLA compliance, High-severity MTTR, phishing simulation rates, and median patch latency against explicit targets.</p></div>
      <div class="card"><h3>Risk Visibility</h3><p>Surface residual risk clusters via an interactive 5×5 heatmap and prioritize top residual risks for leadership review.</p></div>
      <div class="card"><h3>Risk Remediation</h3><p>Connect findings to severity-based SLAs, open-finding aging buckets, named owners, and documented treatment strategies.</p></div>
      <div class="card"><h3>Governance Awareness</h3><p>Provide practical documentation, interactive methodology tools, and hands-on learning scenarios grounded in ISO/IEC 27001, NIST CSF, and COBIT concepts.</p></div>
    </div>
  </section>

  <!-- 3. Features -->
  <section id="features">
    <h2>3. Features &amp; Scope</h2>
    <div class="grid-2">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <h3 style="margin:0">Available Functionality</h3>
          <span class="badge b-live">Implemented</span>
        </div>
        <ul>
          <li><strong>Risk KPI Dashboard</strong> (<code>dashboard.html</code>): Executive narrative, 4 KPI target tiles, 5×5 residual heatmap, top 5 risks, 5 Chart.js visualizations, and full 60-risk ISO 27001 register.</li>
          <li><strong>Product Landing Page</strong> (<code>index.html</code>): Overview with live CSV-computed KPI and heatmap preview.</li>
          <li><strong>Knowledge Center</strong> (<code>docs.html</code>): 10 technical articles with search, TOC, breadcrumbs, formula blocks, and copy-code buttons.</li>
          <li><strong>Interactive Risk Methodology</strong> (<code>methodology.html</code>): 5×5 calculator and 25-cell severity matrix powered by <code>kpis.risk_band()</code>.</li>
          <li><strong>Technical Architecture Page</strong> (<code>architecture.html</code>): System diagram, data pipeline, verified file tree, and testing architecture.</li>
          <li><strong>Cybersecurity Playground</strong> (<code>playground.html</code>): 5 safe, fictional interactive learning exercises with immediate scoring and feedback.</li>
        </ul>
      </div>
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <h3 style="margin:0">Planned Enhancements</h3>
          <span class="badge b-planned">Planned</span>
        </div>
        <ul>
          <li><strong>REST API &amp; PostgreSQL</strong>: Dynamic backend storage and API layer reusing <code>kpis.py</code> rules.</li>
          <li><strong>Authentication &amp; RBAC</strong>: Multi-user workflows with role-based permissions and audit trails.</li>
          <li><strong>Scanner &amp; Ticket Import Adapters</strong>: Direct adapters for common vulnerability scanner and ticketing CSV exports.</li>
          <li><strong>Docker Deployment</strong>: Containerized deployment option for self-hosted teams.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 4. Technology Stack -->
  <section id="stack">
    <h2>4. Technology Stack</h2>
    <div class="grid-3">
      <div class="card"><h3>Python 3</h3><p>Core KPI rules engine (<code>kpis.py</code>), deterministic seeder (<code>generate_data.py</code>), and static page builders.</p></div>
      <div class="card"><h3>pandas (&ge; 2.0)</h3><p>CSV ingestion, date calculations, 3-month rolling windows, and median patch latency aggregation.</p></div>
      <div class="card"><h3>Chart.js v4.4.1</h3><p>Vendored locally in <code>vendor/chart.umd.js</code> and inlined for offline dashboard rendering.</p></div>
      <div class="card"><h3>HTML5, CSS3 &amp; Vanilla JS</h3><p>Centralized Hackademy <code>:root</code> color tokens, light/dark modes, responsive layouts, and interactive tools.</p></div>
      <div class="card"><h3>CSV Data Storage</h3><p>Transparent flat files in <code>data/*.csv</code> that can be audited or swapped with real exports.</p></div>
      <div class="card"><h3>pytest &amp; GitHub Actions</h3><p>Automated unit and build tests in <code>tests/</code> executed on every push via <code>.github/workflows/ci.yml</code>.</p></div>
    </div>
  </section>

  <!-- 5. Development Journey -->
  <section id="journey">
    <h2>5. Development Journey</h2>
    <p>An overview of how the repository evolved incrementally across focused milestones:</p>
    <ol class="journey">
      <li><strong>Core Risk Register &amp; KPI Dashboard</strong><span>Established the deterministic CSV data schemas, 5×5 residual heatmap, rolling KPI charts, and self-contained HTML dashboard output.</span></li>
      <li><strong>KPI Targets, Unit Tests &amp; CI</strong><span>Extracted shared SLA, banding, and target rules into <code>kpis.py</code> with automated <code>pytest</code> coverage and GitHub Actions CI.</span></li>
      <li><strong>Centralized Design System</strong><span>Adopted a unified light/dark CSS custom-property palette derived from the Hackademy visual reference while preserving the dashboard layout.</span></li>
      <li><strong>Multi-Page Product &amp; Learning Platform</strong><span>Expanded incrementally via dedicated feature branches with the Product Landing Page, Knowledge Center, Interactive Risk Methodology, Technical Architecture page, Cybersecurity Playground, and this About page.</span></li>
    </ol>
  </section>

  <!-- 6. Open-Source Information -->
  <section id="open-source">
    <h2>6. Open-Source Information</h2>
    <div class="card">
      <p><strong>License:</strong> __LICENSE_NAME__ (see <code>LICENSE</code> in the repository root).</p>
      <p><strong>Contributions:</strong> Contributions are welcome via dedicated feature branches (`feature/&lt;name&gt;`) targeting <code>main</code>. Please ensure all automated tests pass (`python -m pytest tests/ -q`) and preserve existing KPI calculations before opening a pull request.</p>
      <div class="btn-row">
        <a class="btn btn-primary" href="__REPO_URL__" target="_blank" rel="noopener noreferrer">GitHub Repository →</a>
        <a class="btn" href="__ISSUES_URL__" target="_blank" rel="noopener noreferrer">Report an Issue</a>
        <a class="btn" href="__REPO_URL__/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">View LICENSE</a>
      </div>
    </div>
  </section>

  <!-- 7. Developer Information -->
  <section id="developer">
    <h2>7. Maintainer &amp; Developer Information</h2>
    <div class="profile-card">
      <div class="avatar" aria-hidden="true">__DEV_INITIAL__</div>
      <div style="flex:1;min-width:220px">
        <h3 style="margin:0 0 2px">__DEV_NAME__</h3>
        <div style="font-size:13px;color:var(--color-text-muted);margin-bottom:8px">__DEV_ROLE__</div>
        <p style="margin:0 0 10px;font-size:13.5px;color:var(--color-text-secondary)">__DEV_BIO__</p>
        <a href="__DEV_GITHUB__" target="_blank" rel="noopener noreferrer" style="font-size:13.5px;font-weight:600">GitHub Profile →</a>
      </div>
    </div>
  </section>
</main>

<footer>
  <div class="wrap footer-row">
    <span>RiskOps · __LICENSE_NAME__ · Built with Python, pandas &amp; Chart.js</span>
    <div>
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html">Documentation</a>
      <a href="./playground.html">Playground</a>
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
    lic = read_license_summary()
    dev = DEVELOPER_PROFILE
    html = (
        HTML_TEMPLATE
        .replace("__NAV_LINKS__", render_nav_links("./about.html"))
        .replace("__LICENSE_NAME__", lic)
        .replace("__REPO_URL__", REPO_URL)
        .replace("__ISSUES_URL__", ISSUES_URL)
        .replace("__DEV_INITIAL__", (dev["name"][:1] or "D").upper())
        .replace("__DEV_NAME__", dev["name"])
        .replace("__DEV_ROLE__", dev["role"])
        .replace("__DEV_BIO__", dev["bio"])
        .replace("__DEV_GITHUB__", dev["github_url"])
    )
    (DIST / "about.html").write_text(html)
    (DOCS / "about.html").write_text(html)
    print(f"dist/about.html written ({len(html) // 1024} KB)")
    print(f"docs/about.html written ({len(html) // 1024} KB)")


if __name__ == "__main__":
    build()

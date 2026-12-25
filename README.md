# rskd — Cybersecurity Risk Intelligence

[![CI Build & Test](https://github.com/Devleo05/rskd/actions/workflows/ci.yml/badge.svg)](https://github.com/Devleo05/rskd/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-7755ab)](https://devleo05.github.io/rskd/)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-20221f)
![Static Build](https://img.shields.io/badge/Runtime-Zero--Backend%20Static%20HTML-c0f75b?labelColor=20221f)

**rskd** is a file-based cybersecurity risk register, 5×5 risk quantification engine, and interactive KPI intelligence platform built with Python, pandas, and vendored Chart.js. It transforms plain CSV security records (risks, findings, phishing campaigns, and patch deployments) into an offline-ready static reporting and learning suite with zero backend infrastructure.

---

## Visual Preview

### Home Page & Live CSV Preview (Dark Mode)
![rskd Home Page in Dark Mode](docs/screenshot-home-dark.png)

### Executive Risk KPI Dashboard & 5×5 Residual Heatmap (Light Mode)
![rskd Risk KPI Dashboard in Light Mode](docs/screenshot-dashboard-light.png)

---

## Platform Surface (4 Consolidated Pages)

All four pages share a single pixel-consistent top navigation bar (`site_nav.py`), unified typography (`Fraunces`, `Space Grotesk`, `IBM Plex Mono`), zero-dependency inline stroke SVG icons (`site_icons.py`), and `localStorage`-persisted light/dark themes with circular `startViewTransition` reveals.

| Route | Builder | Output (`dist/` & `docs/`) | Key Capabilities |
|---|---|---|---|
| **Home** | `build_landing.py` | `index.html` | Tight hero + live CSV KPI/5×5 preview, 6 visual capability bento tiles, SVG pipeline diagram, framework/stack strip, and platform explore hub. |
| **Dashboard** | `build_dashboard.py` | `dashboard.html` | Auto-generated executive narrative, 4 KPI target tiles with quarterly deltas, interactive 5×5 residual heatmap, top 5 risks, 5 Chart.js trends with target lines, `<details>` table fallbacks, and full 60-risk ISO 27001 register. |
| **Docs** | `build_docs.py` + `docs_content.py` | `docs.html` | Searchable Knowledge Center (10 cybersecurity/GRC articles), integrated **Interactive 5×5 Risk Calculator & Severity Heatmap**, and **Technical Architecture** diagrams with copy-code buttons and TOC. |
| **Playground** | `build_playground.py` + `playground_scenarios.py` | `playground.html` | 5 safe, fictional hands-on exercises (Risk Identification, Risk Assessment, Phishing Awareness, Incident Classification, Access Control/RBAC) with local-session progress and immediate learning feedback. |

---

## System Architecture

```mermaid
flowchart LR
    subgraph Seed["1. Data Layer"]
        GEN["generate_data.py<br/>(seed 20261108)"] --> CSV["data/*.csv<br/>risks · findings · phishing · patching"]
    end

    subgraph Core["2. Shared Core Modules"]
        KPIS["kpis.py<br/>SLAs · Bands · Targets"]
        NAV["site_nav.py<br/>Topbar · Pre-Paint Theme"]
        THEME["site_theme.py<br/>Tokens · Typography"]
        ICONS["site_icons.py<br/>24x24 Stroke SVGs"]
        CHART["vendor/chart.umd.js<br/>Chart.js v4.4.1"]
    end

    subgraph Builders["3. Static Site Builders (pandas)"]
        B_DASH["build_dashboard.py"]
        B_HOME["build_landing.py"]
        B_DOCS["build_docs.py + docs_content.py"]
        B_PLAY["build_playground.py + playground_scenarios.py"]
    end

    subgraph Artifacts["4. Build Outputs"]
        DIST["dist/*.html<br/>(Offline / Local Server)"]
        DOCS["docs/*.html + .nojekyll<br/>(GitHub Pages)"]
    end

    subgraph QA["5. Verification"]
        TEST["tests/ (22 pytest tests)"]
        CI[".github/workflows/ci.yml"]
    end

    CSV --> B_DASH
    CSV --> B_HOME
    KPIS --> B_DASH
    KPIS --> B_HOME
    KPIS --> B_DOCS
    KPIS --> B_PLAY
    NAV --> Builders
    THEME --> Builders
    ICONS --> Builders
    CHART --> B_DASH

    B_DASH --> DIST
    B_HOME --> DIST
    B_DOCS --> DIST
    B_PLAY --> DIST
    DIST --> DOCS

    TEST --> KPIS
    TEST --> Builders
    CI --> TEST
    CI --> DIST
```

---

## KPI & Risk Quantification Engine

All shared scoring thresholds and target evaluations live in `kpis.py` so the Dashboard, Docs 5×5 Calculator, and Playground never duplicate business logic.

```mermaid
flowchart TD
    R["data/risks.csv<br/>(60 risks)"] --> HEAT["5x5 Residual Heatmap<br/>heat[impact-1][likelihood-1]"]
    R --> TOP["Top 5 Residual Risks &<br/>Full ISO 27001 Register"]
    R --> RB["kpis.risk_band(score)<br/>Low 1-6 · Medium 8-12 · High 15-25"]

    F["data/findings.csv<br/>(428 findings)"] --> WIN["3-Month Rolling Window<br/>months[max(0, i-2):i+1]"]
    WIN --> SLA["SLA Compliance %<br/>closed <= due"]
    WIN --> MTTR["Rolling MTTR (days)<br/>mean(closed - opened)"]
    F --> AGE["Open Findings Aging<br/>kpis.age_bucket(age_days)"]

    P["data/phishing.csv<br/>(12 campaigns)"] --> PH["Click & Report Rates %<br/>100 * count / sent"]
    PA["data/patching.csv<br/>(362 patch events)"] --> LAT["Median Patch Latency<br/>median(applied - released)"]

    SLA --> TS["kpis.tile_status(kpi, value)<br/>good · warn · bad"]
    MTTR --> TS
    PH --> TS
    LAT --> TS
    TS --> NARR["Auto-Generated Executive Summary<br/>& 4 KPI Target Tiles"]
```

### Implemented KPIs & Thresholds (`kpis.py` & `build_dashboard.py`)

| KPI | Exact Calculation | Target (`good`) | Amber (`warn`) | Off Target (`bad`) |
|---|---|---|---|---|
| **SLA Compliance** | `round(100 * mean(closed <= due), 1)` (3-month rolling, resolved findings) | `≥ 90%` | `80% – 89.9%` | `< 80%` |
| **MTTR (High)** | `round(mean((closed - opened).dt.days), 1)` (3-month rolling, High severity) | `≤ 30 days` | `30.1 – 40 days` | `> 40 days` |
| **Phishing Click Rate** | `round(100 * clicked / sent, 1)` (latest monthly campaign) | `≤ 10%` (`< 10%`) | `10.1% – 15%` | `> 15%` |
| **Median Patch Latency** | `median((patch_applied - patch_released).dt.days)` (last 3 months) | `≤ 14 days` | `15 – 21 days` | `> 21 days` |

*Severity SLAs (`SLA_DAYS`): Critical **7d** · High **30d** · Medium **90d**. Open-finding age buckets (`AGE_BUCKETS`): `0-30 days`, `31-60 days`, `61-90 days`, `90+ days`.*

### CSV Data Schemas (`data/*.csv`)

To use real organizational data, replace any file in `data/` matching these schemas and rebuild with `./start.sh --skip-data`:

| File | Required Columns |
|---|---|
| `data/risks.csv` | `id`, `asset`, `threat`, `vulnerability`, `iso_ref`, `likelihood`, `impact`, `inherent_score`, `owner`, `treatment`, `controls`, `residual_likelihood`, `residual_impact`, `residual_score`, `status`, `next_review` |
| `data/findings.csv` | `id`, `source`, `severity`, `opened`, `due`, `closed`, `owner` |
| `data/phishing.csv` | `campaign_date`, `sent`, `clicked`, `reported` |
| `data/patching.csv` | `asset_class`, `patch_released`, `patch_applied` |

---

## Repository Layout

```text
risk-kpi-dashboard/
├── .github/workflows/ci.yml    # GitHub Actions CI: pytest, data seed, 4-page build, HTML checks
├── data/
│   ├── risks.csv               # 60 risks mapped to ISO/IEC 27001:2022 Annex A
│   ├── findings.csv            # 428 findings across Critical, High, Medium severities
│   ├── phishing.csv            # 12 monthly simulated phishing campaigns
│   └── patching.csv            # 362 patch deployment records across 5 asset classes
├── dist/                       # Local / offline self-contained HTML build artifacts (4 pages)
├── docs/                       # GitHub Pages publication mirror (.nojekyll + 4 pages + screenshots)
├── tests/
│   ├── test_kpis.py            # KPI rule boundaries, SLA days, banding, and target evaluation
│   ├── test_landing.py         # 4-page nav contract, CSV preview metrics, Home page build
│   ├── test_docs.py            # Knowledge Center articles, 5x5 matrix parity, architecture path checks
│   ├── test_playground.py      # Evaluation logic for all 5 playground exercises + safety checks
│   ├── test_startup.py         # Single-command run.py pipeline verification
│   └── test_ui_system.py       # Inline SVG icons, pre-paint theme script, startViewTransition, topbar parity
├── vendor/
│   └── chart.umd.js            # Vendored Chart.js v4.4.1 (inlined at build time)
├── kpis.py                     # Pure-Python shared KPI constants and scoring rules
├── generate_data.py            # Deterministic synthetic data seeder (seed 20261108)
├── site_nav.py                 # Shared 4-page topbar, pre-paint theme script & view-transition JS
├── site_theme.py               # Centralized Hackademy tokens, typography & topbar CSS
├── site_icons.py               # Zero-dependency 24x24 inline stroke SVG icon library
├── build_dashboard.py          # Computes KPIs & renders dist/dashboard.html
├── build_landing.py            # Renders dist/index.html & docs/index.html (+ syncs docs/dashboard.html)
├── docs_content.py             # Documentation articles, 5x5 model & verified path table
├── build_docs.py               # Renders dist/docs.html & docs/docs.html
├── playground_scenarios.py     # Fictional cybersecurity exercises & Python evaluators
├── build_playground.py         # Renders dist/playground.html & docs/playground.html
├── run.py                      # Cross-platform bootstrapper, builder, test runner & local server
├── start.sh                    # Single-command shell launcher wrapping run.py
├── METHODOLOGY.md              # Detailed 5x5 scoring matrix and KPI design rationale
└── requirements.txt            # Runtime dependency (pandas>=2.0)
```

---

## Quick Start

### Single-Command Startup (Recommended)

Bootstraps `venv/` and dependencies (if needed), generates demo CSVs, builds all 4 pages, runs all 22 tests, starts a local HTTP server, and opens the site in your browser:

```bash
./start.sh
# or cross-platform (macOS / Linux / Windows):
python3 run.py
```

Useful flags:
- `./start.sh --build-only` — run the full build + test pipeline and exit without starting a server
- `./start.sh --skip-data` — preserve custom CSV exports in `data/`
- `./start.sh --port 8080` — serve on a custom port (auto-increments if busy)
- `./start.sh --no-open` — start the server without launching a browser tab

### Manual Step-by-Step Setup

```bash
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt pytest

python generate_data.py             # seed deterministic demo data into data/*.csv
python build_dashboard.py           # build dist/dashboard.html
python build_landing.py             # build dist/index.html + docs/ sync
python build_docs.py                # build dist/docs.html + docs/docs.html
python build_playground.py          # build dist/playground.html + docs/playground.html
python -m pytest tests/ -q          # run automated test suite
```

---

## CI/CD & Deployment Workflow

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant Feat as feature/* Branch
    participant Main as main Branch
    participant CI as GitHub Actions (ci.yml)
    participant Pages as GitHub Pages (/docs)

    Dev->>Feat: Implement scoped change & run ./start.sh --build-only
    Feat->>Feat: Verify python -m pytest tests/ -q (22 tests)
    Feat->>Main: Merge (--no-ff) after green verification
    Main->>CI: Trigger CI workflow on push / PR
    CI->>CI: Install pandas + pytest & run pytest tests/ -q
    CI->>CI: Run generate_data.py & all 4 static builders
    CI->>CI: Sanity-check dist/index, dashboard, docs, playground
    Main->>Pages: Deploy /docs automatically to devleo05.github.io/rskd
```

Automated coverage (`python -m pytest tests/ -q`) spans **6 test modules (22 tests)**:
- `tests/test_kpis.py` — SLA definitions, aging bucket edges, 5×5 risk band edges, higher/lower-is-better target evaluation.
- `tests/test_landing.py` — 4-page nav contract, CSV preview aggregation, Home page rendering.
- `tests/test_docs.py` — All 12 Knowledge Center/Methodology/Architecture articles, 25-cell matrix parity with `kpis.risk_band()`, build-time repository path verification.
- `tests/test_playground.py` — Scoring logic for all 5 interactive exercises plus safety checks.
- `tests/test_startup.py` — End-to-end `run.py --build-only` pipeline verification.
- `tests/test_ui_system.py` — Inline SVG icon contract, pre-paint theme script, `startViewTransition`, typography, and unified `.site-topbar` parity across all 4 pages.

---

## Engineering Decisions & Scope Boundaries

### Intentional Design Choices
- **Computed executive narrative**: The executive summary paragraph in `build_dashboard.py` is synthesized directly from computed CSV metrics so narrative and charts can never drift.
- **3-month rolling windows**: Smooths small monthly Critical-severity sample counts while preserving quarterly trend visibility.
- **Median patch latency**: Prevents right-skewed legacy straggler systems from distorting typical operational patching speed.
- **Offline-first static output**: Chart.js v4.4.1 (`vendor/chart.umd.js`) and all SVG icons (`site_icons.py`) are inlined at build time so every HTML artifact works offline via `file://` as well as on GitHub Pages.
- **Accessible theming**: WCAG AA/AAA contrast in both light (`#f5f3eb` / `#fffef8`) and dark (`#0d0f12` / `#1b1d1a`) modes, table fallbacks under every chart, and zero-flash pre-paint theme hydration via `localStorage`.

### Scope Boundaries & Planned Evolution
- **What rskd does not do**: rskd is an offline reporting, risk quantification, and educational platform. It does **not** perform automated network scanning, ingest live SIEM/EDR telemetry, execute real phishing/attack payloads, or confer formal ISO/IEC 27001, NIST CSF, or COBIT compliance certification.
- **Planned future evolution (not yet implemented)**: REST API over `kpis.py`, PostgreSQL storage replacing flat CSVs, SSO/OIDC authentication, Role-Based Access Control (RBAC), multi-user risk editing workflows, scanner/ticket import adapters, and Docker deployment.

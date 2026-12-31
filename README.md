# rskd — Cybersecurity Risk Intelligence

[![CI Build & Test](https://github.com/Devleo05/rskd/actions/workflows/ci.yml/badge.svg)](https://github.com/Devleo05/rskd/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-7755ab)](https://devleo05.github.io/rskd/)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-20221f)
![Dual Mode](https://img.shields.io/badge/Runtime-Offline%20Static%20%2B%20Live%20FastAPI-c0f75b?labelColor=20221f)

**rskd** is a cybersecurity risk register, 5×5 risk quantification engine, SIEM ingestion & normalization pipeline, and interactive KPI intelligence platform built with Python, pandas, Pydantic, SQLite, FastAPI, and vendored Chart.js.

It runs in **two deployment modes**:
- **Live Interactive Mode (`./start.sh --live`)**: FastAPI backend (`api.py`) + SQLite persistence (`storage/repository.py`) serving all 4 pages alongside live `/api/*` endpoints, in-browser Risk CRUD, multi-format SIEM/log ingestion, opt-in AI insights & incident summarization, and a read-only Natural-Language Dashboard Assistant.
- **Offline Static Mode (`./start.sh`)**: Zero-backend self-contained HTML build (`dist/` & `docs/`) that works completely offline via `file://` or on GitHub Pages.

---

## Visual Preview

### Home Page & Live CSV Preview (Dark Mode)
![rskd Home Page in Dark Mode](docs/screenshot-home-dark.png)

### Executive Risk KPI Dashboard & 5×5 Residual Heatmap (Light Mode)
![rskd Risk KPI Dashboard in Light Mode](docs/screenshot-dashboard-light.png)

---

## Platform Surface (4 Consolidated Pages)

All four pages share a unified top navigation bar (`site_nav.py`), typography (`Fraunces`, `Space Grotesk`, `IBM Plex Mono`), zero-dependency inline stroke SVG icons (`site_icons.py`), and an icon-only Sun/Moon theme toggle with `localStorage` persistence and circular `startViewTransition` reveals.

| Route | Builder | Output (`dist/` & `docs/`) | Key Capabilities |
|---|---|---|---|
| **Home** | `build_landing.py` | `index.html` | Tight hero + live KPI/5×5 preview, 6 capability bento tiles, SVG pipeline diagram, framework/stack strip, and explore hub. |
| **Dashboard** | `build_dashboard.py` | `dashboard.html` | Dynamic executive narrative, 4 KPI tiles with quarterly deltas, interactive 5×5 residual heatmap, top 5 risks, 5 Chart.js trends with target lines, `<details>` table fallbacks, full ISO 27001 register, plus live-API toolbar (`+ Add Risk`, `Ingest Events`, `AI Insights`, `Ask rskd` drawer) when served via `--live`. |
| **Docs** | `build_docs.py` + `docs_content.py` | `docs.html` | Searchable Knowledge Center (12 cybersecurity/GRC articles), integrated **Interactive 5×5 Risk Calculator & Severity Heatmap**, and **Technical Architecture** diagrams with copy-code buttons and TOC. |
| **Playground** | `build_playground.py` + `playground_scenarios.py` | `playground.html` | 5 safe, fictional hands-on exercises (Risk Identification, Risk Assessment, Phishing Awareness, Incident Classification, Access Control/RBAC) with local-session progress and immediate learning feedback. |

---

## System Architecture

```mermaid
flowchart LR
    subgraph Sources["1. Data & SIEM Sources"]
        CSV["CSV / JSON / NDJSON / Syslog / CEF / LEEF"]
        SIEM["Splunk · Microsoft Sentinel · IBM QRadar<br/>(File Export or REST API)"]
    end

    subgraph Ingest["2. Ingestion & Normalization"]
        ING["ingestion/<br/>BaseAdapter · IngestionPipeline"]
        NORM["normalization/<br/>CanonicalSecurityEvent · Field & Severity Mappers<br/>Validator + Quarantine · SHA-256 Deduplicator"]
    end

    subgraph Core["3. Storage & Deterministic Core"]
        DB["storage/repository.py<br/>SQLite (PostgreSQL-portable SQL)"]
        ENG["analytics.py + kpis.py<br/>SLAs · Bands · Rolling KPIs · Heatmap"]
    end

    subgraph Live["4. Backend API & Opt-In AI"]
        API["api.py (FastAPI)<br/>/api/kpis · /api/risks · /api/ingest<br/>/api/ai/* · /api/assistant/ask"]
        AI["ai/<br/>Provider · Summarizer · ISO Insights<br/>Read-Only NLQ Assistant"]
    end

    subgraph Output["5. Presentation & QA"]
        BUILD["Static Builders + site_nav/theme/icons<br/>dist/*.html & docs/*.html"]
        QA["tests/ (62 pytest tests)<br/>.github/workflows/ci.yml"]
    end

    CSV --> ING
    SIEM --> ING
    ING --> NORM
    NORM --> DB
    NORM --> ENG
    DB --> ENG
    ENG --> API
    DB --> API
    API <--> AI
    ENG --> BUILD
    API --> BUILD
    QA --> ENG
    QA --> API
    QA --> BUILD
```

---

## KPI & Risk Quantification Engine

All shared scoring thresholds and target evaluations live in `kpis.py`, while rolling aggregation, aging, heatmap computation, and dynamic executive summary logic live in `analytics.py`. AI never calculates KPIs, SLA percentages, MTTR, or 5×5 scores.

### Implemented KPIs & Thresholds (`kpis.py` & `analytics.py`)

| KPI | Exact Calculation | Target (`good`) | Amber (`warn`) | Off Target (`bad`) |
|---|---|---|---|---|
| **SLA Compliance** | `round(100 * mean(closed <= due), 1)` (3-month rolling, resolved findings) | `≥ 90%` | `80% – 89.9%` | `< 80%` |
| **MTTR (High)** | `round(mean((closed - opened).dt.days), 1)` (3-month rolling, High severity) | `≤ 30 days` | `30.1 – 40 days` | `> 40 days` |
| **Phishing Click Rate** | `round(100 * clicked / sent, 1)` (latest monthly campaign) | `≤ 10%` | `10.1% – 15%` | `> 15%` |
| **Median Patch Latency** | `median((patch_applied - patch_released).dt.days)` (last 3 months) | `≤ 14 days` | `15 – 21 days` | `> 21 days` |

*Severity SLAs (`SLA_DAYS`): Critical **7d** · High **30d** · Medium **90d**. Open-finding age buckets (`AGE_BUCKETS`): `0-30 days`, `31-60 days`, `61-90 days`, `90+ days`. 5×5 matrix bands (`risk_band`): Low **1–6** · Medium **8–12** · High **15–25**.*

---

## Backend REST API (`api.py`)

When running in live mode (`./start.sh --live` or `uvicorn api:app`), FastAPI serves both the 4 UI pages at `/` and the REST API (with interactive Swagger UI at `/api/docs`):

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | `GET` | Health status, SQLite path, and record counts |
| `/api/kpis` | `GET` | Deterministic KPI snapshot, rolling series, heatmap payload, and `tile_statuses` |
| `/api/risks` | `GET` / `POST` | List risks (filterable by `band`, `status`, `owner`) or create/update validated risks |
| `/api/ingest/{source}` | `POST` | Run `IngestionPipeline` (`csv`, `json`, `syslog`, `splunk`, `sentinel`, `qradar`) and upsert to SQLite |
| `/api/export/static` | `POST` | Render a self-contained static `dashboard.html` snapshot from current SQLite state |
| `/api/ai/summarize` | `POST` | Grouped incident summarization with strict event-ID grounding (deterministic fallback if no API key) |
| `/api/ai/insights` | `GET` | KPI trend explanations and ISO 27001 Annex A remediation recommendations |
| `/api/assistant/ask` | `POST` | Natural-language Q&A routed strictly through read-only query tools (no raw SQL) |

---

## Repository Layout

```text
risk-kpi-dashboard/
├── .github/workflows/ci.yml        # GitHub Actions CI: full deps, 62 pytest tests, 4-page build & HTML checks
├── normalization/
│   ├── canonical_schema.py         # Pydantic CanonicalSecurityEvent & DataFrame projection
│   ├── severity_mapper.py          # CVSS, Splunk, QRadar, Sentinel, P0–P4 -> canonical severity
│   ├── field_mapper.py             # Dict/JSON/YAML field mapper, UTC timestamps, asset aliases
│   ├── validator.py                # Non-fatal batch validator & structured quarantine records
│   └── deduplicator.py             # Deterministic SHA-256 fingerprinting & upsert merge
├── ingestion/
│   ├── base_adapter.py             # Abstract BaseAdapter & IngestionPipeline (+ quarantine JSONL)
│   ├── csv_adapter.py              # pandas CSV adapter (with built-in data/findings.csv preset)
│   ├── json_adapter.py             # JSON array, wrapped container, and NDJSON adapter
│   ├── syslog_adapter.py           # RFC 5424 Syslog, CEF, and LEEF regex parser
│   ├── splunk_adapter.py           # Splunk notable events (JSON/CSV export & REST Search API)
│   ├── sentinel_adapter.py         # Microsoft Sentinel alerts (JSON export & Azure Log Analytics API)
│   └── qradar_adapter.py           # IBM QRadar offenses (JSON export & QRadar REST API)
├── storage/
│   └── repository.py               # SQLite persistence layer (canonical_events, risks, campaigns, patches, runs)
├── ai/
│   ├── provider.py                 # Env-configured OpenAI-compatible LLM client, prompt sanitization, DisabledProvider
│   ├── summarizer.py               # Grounded incident summarization with deterministic fallback
│   ├── insights.py                 # KPI trend & ISO 27001 remediation advisor
│   └── assistant.py                # Read-only tool-calling NLQ Dashboard Assistant
├── analytics.py                    # Shared CSV/SQLite KPI engine, heatmap, aging & dynamic narrative
├── api.py                          # FastAPI backend serving /api/* and dist/ static UI
├── kpis.py                         # Pure-Python shared KPI constants and scoring rules
├── generate_data.py                # Deterministic synthetic data seeder (seed 20261108)
├── site_nav.py / site_theme.py / site_icons.py  # Shared topbar, icon-only theme toggle, tokens & SVGs
├── build_dashboard.py / build_landing.py / build_docs.py / build_playground.py
├── run.py / start.sh               # Cross-platform bootstrapper, builder, ingester, tester & server launcher
├── data/                           # Flat CSV datasets (risks, findings, phishing, patching)
├── dist/ & docs/                   # Generated self-contained HTML build artifacts & GitHub Pages mirror
├── tests/                          # 12 pytest test modules (62 tests) + tests/fixtures/
├── requirements.txt                # Core CLI dependencies (pandas, pydantic, httpx)
└── requirements-server.txt         # Live backend dependencies (fastapi, uvicorn)
```

---

## Quick Start

### Live Interactive Mode (FastAPI + SQLite + Interactive Dashboard)
Bootstraps dependencies, builds all 4 pages, seeds `data/rskd.db` if empty, and starts the live interactive server at `http://127.0.0.1:8000/dashboard.html`:

```bash
./start.sh --live --skip-data
# or directly:
python3 run.py --live --skip-data
```

### Offline Static Mode (Zero Backend)
Generates demo CSVs, builds all 4 static pages, runs all 62 tests, and serves `dist/` locally:

```bash
./start.sh
```

### Useful CLI Flags (`./start.sh` / `python3 run.py`)
- `--live` — start FastAPI + SQLite interactive server (UI + `/api/*` + `/api/docs`)
- `--build-only` — run build + test pipeline and exit without starting a server
- `--skip-data` — preserve custom CSV exports in `data/`
- `--ingest <path> --format <csv|json|syslog|splunk|sentinel|qradar>` — ingest & normalize external security events into the build (or into SQLite when combined with `--db`)
- `--db <path>` — build static pages from a SQLite database instead of flat CSVs
- `--port 8080` — serve on a custom port (auto-increments if busy)
- `python build_dashboard.py --with-ai` — opt-in AI enrichment of the executive summary (requires `RSKD_AI_API_KEY` or `OPENAI_API_KEY`; falls back cleanly if unset)

### Environment Variables (Optional Integrations)
- **AI Provider**: `RSKD_AI_API_KEY` (or `OPENAI_API_KEY`), `RSKD_AI_BASE_URL` (optional, works with OpenAI/Ollama/compatible endpoints), `RSKD_AI_MODEL`
- **SIEM REST APIs**: `SPLUNK_BASE_URL` + `SPLUNK_TOKEN`, `SENTINEL_WORKSPACE_ID` + `SENTINEL_ACCESS_TOKEN`, `QRADAR_BASE_URL` + `QRADAR_SEC_TOKEN`

---

## Automated Testing & CI/CD

Automated coverage (`python -m pytest tests/ -q`) spans **12 test modules (62 tests)**:
- `tests/test_kpis.py` & `tests/test_analytics.py` — KPI boundaries, XSS/script-injection escaping, partial/small dataset guards, dynamic narrative direction.
- `tests/test_normalization.py` — CVSS/Splunk/QRadar/Sentinel/P0–P4 severity scales, UTC timestamps, YAML/dict mapping, quarantine, SHA-256 deduplication.
- `tests/test_ingestion.py` & `tests/test_siem_adapters.py` — CSV/JSON/NDJSON/RFC 5424/CEF/LEEF ingestion and mocked Splunk/Sentinel/QRadar REST APIs (`httpx.MockTransport`).
- `tests/test_storage_and_api.py` — SQLite idempotent upserts, CSV seeding, FastAPI `TestClient` CRUD/ingest/export, and `--db` builds.
- `tests/test_ai_layer.py` & `tests/test_assistant.py` — Grounded ID citations, prompt-injection sanitization, deterministic fallback, and read-only NLQ tool allowlist safety.
- `tests/test_landing.py`, `tests/test_docs.py`, `tests/test_playground.py`, `tests/test_startup.py`, `tests/test_ui_system.py` — 4-page build parity, icon-only theme button, inline JS syntax verification (`node --check`).

---

## Engineering Decisions & Scope Boundaries

### Intentional Design Choices
- **Deterministic KPI math**: `kpis.py` and `analytics.py` own every calculation; the opt-in AI layer only summarizes, explains, or routes read-only queries.
- **Dual deployment**: Keeping static HTML generation intact ensures offline `file://` and GitHub Pages demos always work, while `--live` unlocks persistence, ingestion, and interactive workflows.
- **Security hardening**: All CSV/API strings rendered into HTML tables and inline JSON payloads are escaped against XSS and `</script>` breakout; LLM inputs are sanitized and outputs are strictly grounded to real IDs.

### Scope Boundaries & Remaining Enterprise Evolution
- **What rskd does not do**: rskd does **not** perform active network scanning, execute real attack/phishing payloads, or confer formal ISO/IEC 27001, NIST CSF, or COBIT certification.
- **Future enterprise milestones (not yet implemented)**: PostgreSQL deployment migration, SSO/OIDC authentication, Role-Based Access Control (RBAC), multi-user approval workflows & audit trails, and Docker Compose packaging.

#!/usr/bin/env python3
"""Render the Interactive Cybersecurity Playground
(dist/playground.html and docs/playground.html).
"""
import json
from pathlib import Path

from playground_scenarios import get_playground_payload
from site_icons import icon
from site_nav import PRE_PAINT_THEME_SCRIPT, render_nav_links, render_theme_button, render_theme_toggle_js
from site_theme import AMBIENT_GRID_HTML, EDITORIAL_SURFACES_CSS, FONT_LINKS_HTML, SHARED_THEME_CSS

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DOCS = ROOT / "docs"
DIST.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cybersecurity Playground – rskd</title>
<meta name="description" content="Interactive cybersecurity learning playground: risk identification, 5x5 risk assessment challenge, phishing awareness, incident classification, and RBAC least-privilege scenarios.">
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
  --color-shadow: rgba(32, 34, 31, 0.14);

  --color-critical: #913c23;
  --color-critical-bg: #f8d7c5;
  --color-warning: #f59e0b;
  --color-warning-bg: #f5e6c8;
  --color-warning-ink: #20221f;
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
    --color-critical-bg: rgba(239, 68, 68, 0.18);
    --color-warning: #f59e0b;
    --color-warning-bg: rgba(245, 158, 11, 0.20);
    --color-warning-ink: #f5f3eb;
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
  --color-critical-bg: rgba(239, 68, 68, 0.18);
  --color-warning: #f59e0b;
  --color-warning-bg: rgba(245, 158, 11, 0.20);
  --color-warning-ink: #f5f3eb;
  --color-success: #c0f75b;
  --color-success-bg: rgba(192, 247, 91, 0.16);
}

* { box-sizing: border-box; }
::selection { background: var(--color-primary-soft); color: var(--color-on-secondary); }
body {
  margin: 0;
  background: var(--color-background);
  color: var(--color-text-primary);
  font: 14.5px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif;
}
a { color: var(--color-primary); }
a:focus-visible, button:focus-visible, select:focus-visible, input:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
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

.wrap { max-width: 1180px; margin: 0 auto; padding: 28px 20px 64px; }

/* Hub Header & Progress */
.hub-head {
  display: flex; justify-content: space-between; align-items: flex-end;
  gap: 20px; flex-wrap: wrap; margin-bottom: 24px;
}
.eyebrow {
  display: inline-block; padding: 3px 10px; border-radius: 999px;
  background: var(--color-accent-tint); color: var(--color-primary);
  border: 1px solid var(--color-border); font-size: 12px; font-weight: 600; margin-bottom: 8px;
}
.hub-head h1 { font-size: clamp(26px, 3.2vw, 36px); line-height: 1.15; margin: 0 0 8px; letter-spacing: -0.02em; }
.hub-head p { margin: 0; max-width: 650px; color: var(--color-text-secondary); }

.progress-card {
  min-width: 240px;
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 12px 16px;
}
.progress-top { display: flex; justify-content: space-between; font-size: 12.5px; font-weight: 600; margin-bottom: 6px; }
.progress-track { height: 8px; border-radius: 999px; background: var(--color-surface-elevated); overflow: hidden; }
.progress-fill { height: 100%; background: var(--color-primary); width: 0%; transition: width 0.25s ease; }

/* Exercise Hub Grid */
.ex-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.ex-card {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 18px; display: flex; flex-direction: column; gap: 10px;
  transition: border-color 0.2s ease;
}
.ex-card:hover { border-color: var(--color-primary); }
.ex-meta { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.badge {
  display: inline-block; font-size: 11px; font-weight: 600;
  padding: 2px 8px; border-radius: 999px; border: 1px solid var(--color-border);
}
.b-diff { background: var(--color-accent-tint); color: var(--color-primary); }
.b-time { background: var(--color-surface-elevated); color: var(--color-text-muted); }
.b-done { background: var(--color-success-bg); color: var(--color-success); border-color: var(--color-success); }
.ex-card h2 { font-size: 16.5px; margin: 0; }
.ex-card p { margin: 0; font-size: 13.5px; color: var(--color-text-secondary); flex: 1; }

/* Buttons */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 9px 15px; border-radius: 8px; font: inherit; font-size: 13.5px; font-weight: 600;
  cursor: pointer; border: 1px solid var(--color-border); text-decoration: none;
}
.btn-primary {
  background: var(--color-secondary); color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}
.btn-primary:hover { background: var(--color-secondary-hover); }
.btn-secondary { background: var(--color-surface); color: var(--color-text-primary); }
.btn-secondary:hover { background: var(--color-accent-tint); border-color: var(--color-primary); color: var(--color-primary); }

/* Exercise Workspace */
.workspace { display: none; }
.workspace.active { display: block; }
.ws-bar {
  display: flex; justify-content: space-between; align-items: center; gap: 12px;
  flex-wrap: wrap; margin-bottom: 16px;
}
.ws-card {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 10px; padding: 22px 24px;
}
.ws-card h2 { font-size: 22px; margin: 0 0 6px; }
.ws-sub { margin: 0 0 18px; color: var(--color-text-secondary); font-size: 14px; }

.scenario-item {
  background: var(--color-background); border: 1px solid var(--color-border);
  border-radius: 8px; padding: 14px 16px; margin-bottom: 14px;
}
.scenario-item h3 { font-size: 14.5px; margin: 0 0 6px; }
.scenario-item p { margin: 0 0 10px; font-size: 13.5px; color: var(--color-text-secondary); }

.controls-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px; }
label.field { display: flex; flex-direction: column; gap: 4px; font-size: 12px; font-weight: 600; color: var(--color-text-secondary); }
select {
  padding: 7px 9px; border-radius: 6px; border: 1px solid var(--color-border);
  background: var(--color-surface); color: var(--color-text-primary); font: inherit; font-size: 13px;
}

/* Email card */
.email-box {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: 8px; overflow: hidden; margin-bottom: 12px;
}
.email-head {
  background: var(--color-surface-elevated); padding: 10px 14px;
  border-bottom: 1px solid var(--color-border); font-size: 12.5px; color: var(--color-text-secondary);
}
.email-head div { margin-bottom: 2px; }
.email-body {
  padding: 12px 14px; white-space: pre-wrap; font-size: 13.5px; color: var(--color-text-primary);
}
.check-list { display: flex; flex-direction: column; gap: 7px; }
.check-item {
  display: flex; align-items: flex-start; gap: 8px; padding: 7px 10px;
  border-radius: 6px; border: 1px solid var(--color-border); background: var(--color-surface);
  font-size: 13px; cursor: pointer;
}
.check-item:hover { background: var(--color-surface-hover); }

/* Yes/No RBAC toggle */
.yn-group { display: flex; gap: 10px; }
.yn-btn {
  padding: 7px 18px; border-radius: 6px; border: 1px solid var(--color-border);
  background: var(--color-surface); color: var(--color-text-primary);
  font: inherit; font-size: 13px; font-weight: 600; cursor: pointer;
}
.yn-btn.selected {
  background: var(--color-secondary); color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}

.ws-actions { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 18px; }

/* Feedback panel */
.feedback {
  margin-top: 20px; border-radius: 10px; padding: 18px 20px;
  background: var(--color-surface-elevated); border: 1px solid var(--color-border);
  border-left: 4px solid var(--color-primary);
}
.fb-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }
.fb-score { font-size: 20px; font-weight: 700; }
.fb-item {
  padding: 10px 12px; border-radius: 8px; margin-bottom: 8px;
  background: var(--color-surface); border: 1px solid var(--color-border); font-size: 13px;
}
.fb-item.ok { border-left: 4px solid var(--color-success); }
.fb-item.err { border-left: 4px solid var(--color-critical); }
.fb-lesson {
  margin-top: 12px; padding: 10px 12px; border-radius: 8px;
  background: var(--color-accent-tint); font-size: 13.5px; color: var(--color-text-primary);
}
.fb-doc { margin-top: 10px; font-size: 13px; }

footer { padding: 24px 20px 36px; border-top: 1px solid var(--color-border); color: var(--color-text-muted); font-size: 13px; }
.footer-inner { max-width: 1180px; margin: 0 auto; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.footer-inner a { text-decoration: none; color: var(--color-text-secondary); margin-left: 14px; }
.footer-inner a:hover { color: var(--color-primary); }

@media (max-width: 960px) { .ex-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 640px) { .ex-grid { grid-template-columns: 1fr; } .ws-card { padding: 16px; } }
__SHARED_THEME_CSS__
__EDITORIAL_CSS__
</style>
</head>
<body>
__AMBIENT_GRID__

<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="./index.html">
      <span class="brand-mark" aria-hidden="true">r</span>
      <span>rskd</span>
    </a>
    <nav class="top-links" aria-label="Primary navigation">
      __NAV_LINKS__
    </nav>
    __THEME_BTN__
  </div>
</header>

<main class="wrap">
  <!-- 1. Playground Landing Hub -->
  <section id="hubView">
    <div class="hub-head">
      <div>
        <span class="eyebrow">__IC_PLAY__ Hands-On Learning · Safe Fictional Scenarios</span>
        <h1>Interactive Cybersecurity Playground</h1>
        <p>
          Practice identifying risks, scoring 5×5 likelihood and impact, spotting phishing indicators,
          classifying security incidents, and enforcing least-privilege access control.
        </p>
      </div>
      <div class="progress-card" aria-live="polite">
        <div class="progress-top">
          <span>Session Progress</span>
          <span id="progressText">0 / 5 completed</span>
        </div>
        <div class="progress-track"><div id="progressFill" class="progress-fill"></div></div>
      </div>
    </div>
    <div id="exGrid" class="ex-grid"></div>
  </section>

  <!-- Active Exercise Workspace -->
  <section id="workspaceView" class="workspace" aria-live="polite">
    <div class="ws-bar">
      <button id="backBtn" class="btn btn-secondary" type="button">← Back to Playground</button>
      <div id="wsMeta" class="ex-meta"></div>
    </div>
    <div class="ws-card">
      <h2 id="wsTitle"></h2>
      <p id="wsSub" class="ws-sub"></p>
      <form id="wsForm"></form>
      <div class="ws-actions">
        <button id="submitBtn" class="btn btn-primary" type="button">Submit Answers</button>
        <button id="resetBtn" class="btn btn-secondary" type="button">Reset Exercise</button>
      </div>
      <div id="feedbackArea"></div>
    </div>
  </section>
</main>

<footer>
  <div class="footer-inner">
    <span>rskd Playground · All scenarios are fictional and safe (no external phishing or credential collection)</span>
    <div>
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html">Docs</a>
      <a href="./playground.html">Playground</a>
    </div>
  </div>
</footer>

<script>
const PAYLOAD = __PAYLOAD_JSON__;
const EXERCISES = PAYLOAD.exercises;
const BAND_BY_SCORE = PAYLOAD.bandByScore;
const COMPLETED = {}; // Local session progress only (no fake global stats)
let activeEx = null;

/* Theme toggle */
__THEME_TOGGLE_JS__

function renderHub() {
  const grid = document.getElementById('exGrid');
  grid.replaceChildren();
  const doneCount = Object.keys(COMPLETED).length;
  document.getElementById('progressText').textContent = `${doneCount} / ${EXERCISES.length} completed`;
  document.getElementById('progressFill').style.width = `${Math.round((doneCount / EXERCISES.length) * 100)}%`;

  EXERCISES.forEach(ex => {
    const card = document.createElement('div');
    card.className = 'ex-card';
    const done = COMPLETED[ex.id];
    card.innerHTML =
      `<div class="ex-meta">` +
      `<span class="badge b-diff">${ex.difficulty}</span>` +
      `<span class="badge b-time">~${ex.minutes} min</span>` +
      (done ? `<span class="badge b-done">Completed · ${done.score}/${done.total}</span>` : '') +
      `</div>` +
      `<h2>${ex.title}</h2>` +
      `<p>${ex.summary}</p>`;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'btn btn-primary';
    btn.textContent = done ? 'Review / Retry Exercise →' : 'Start Exercise →';
    btn.addEventListener('click', () => openExercise(ex.id));
    card.appendChild(btn);
    grid.appendChild(card);
  });
}

function openExercise(id) {
  activeEx = EXERCISES.find(e => e.id === id);
  if (!activeEx) return;
  document.getElementById('hubView').style.display = 'none';
  document.getElementById('workspaceView').classList.add('active');
  document.getElementById('wsTitle').textContent = activeEx.title;
  document.getElementById('wsSub').textContent = activeEx.orgContext || activeEx.summary;
  document.getElementById('wsMeta').innerHTML =
    `<span class="badge b-diff">${activeEx.difficulty}</span><span class="badge b-time">~${activeEx.minutes} min</span>`;
  document.getElementById('feedbackArea').replaceChildren();
  renderForm(activeEx);
  window.scrollTo({ top: 0, behavior: 'instant' });
}

document.getElementById('backBtn').addEventListener('click', () => {
  document.getElementById('workspaceView').classList.remove('active');
  document.getElementById('hubView').style.display = 'block';
  renderHub();
});

document.getElementById('resetBtn').addEventListener('click', () => {
  if (activeEx) openExercise(activeEx.id);
});

function makeSelect(name, options) {
  const sel = document.createElement('select');
  sel.name = name;
  const def = document.createElement('option');
  def.value = ''; def.textContent = 'Select…';
  sel.appendChild(def);
  options.forEach(o => {
    const opt = document.createElement('option');
    opt.value = String(o); opt.textContent = String(o);
    sel.appendChild(opt);
  });
  return sel;
}

function renderForm(ex) {
  const form = document.getElementById('wsForm');
  form.replaceChildren();

  if (ex.id === 'risk-identification') {
    ex.items.forEach((it, idx) => {
      const box = document.createElement('div');
      box.className = 'scenario-item';
      box.innerHTML = `<h3>Weakness ${idx + 1}</h3><p>${it.weakness}</p>`;
      const row = document.createElement('div');
      row.className = 'controls-row';
      const l1 = document.createElement('label'); l1.className = 'field'; l1.textContent = 'Risk Category';
      l1.appendChild(makeSelect(`${it.id}-cat`, ex.categoryOptions));
      const l2 = document.createElement('label'); l2.className = 'field'; l2.textContent = 'Severity Band';
      l2.appendChild(makeSelect(`${it.id}-sev`, ex.severityOptions));
      row.append(l1, l2);
      box.appendChild(row);
      form.appendChild(box);
    });
  } else if (ex.id === 'risk-assessment') {
    ex.scenarios.forEach((sc, idx) => {
      const box = document.createElement('div');
      box.className = 'scenario-item';
      box.innerHTML = `<h3>Scenario ${idx + 1}: ${sc.title}</h3><p>${sc.description}</p>`;
      const row = document.createElement('div');
      row.className = 'controls-row';
      const l1 = document.createElement('label'); l1.className = 'field'; l1.textContent = 'Likelihood (1–5)';
      const s1 = makeSelect(`${sc.id}-lik`, [1, 2, 3, 4, 5]); l1.appendChild(s1);
      const l2 = document.createElement('label'); l2.className = 'field'; l2.textContent = 'Impact (1–5)';
      const s2 = makeSelect(`${sc.id}-imp`, [1, 2, 3, 4, 5]); l2.appendChild(s2);
      const l3 = document.createElement('label'); l3.className = 'field'; l3.textContent = 'Risk Treatment';
      const s3 = makeSelect(`${sc.id}-treat`, ex.treatmentOptions); l3.appendChild(s3);
      const live = document.createElement('div');
      live.style.cssText = 'font-size:12px;color:var(--color-primary);font-weight:600;margin-top:8px';
      const upd = () => {
        const lv = Number(s1.value), iv = Number(s2.value);
        live.textContent = (lv && iv) ? `Computed: ${lv} × ${iv} = ${lv * iv} (${BAND_BY_SCORE[lv * iv]})` : '';
      };
      s1.addEventListener('change', upd); s2.addEventListener('change', upd);
      row.append(l1, l2, l3);
      box.append(row, live);
      form.appendChild(box);
    });
  } else if (ex.id === 'phishing-awareness') {
    ex.emails.forEach((em, idx) => {
      const box = document.createElement('div');
      box.className = 'scenario-item';
      box.innerHTML =
        `<h3>Email ${idx + 1}</h3>` +
        `<div class="email-box"><div class="email-head">` +
        `<div><strong>From:</strong> ${em.from}</div>` +
        `<div><strong>To:</strong> ${em.to}</div>` +
        `<div><strong>Subject:</strong> ${em.subject}</div>` +
        `<div><strong>Attachment:</strong> ${em.attachment}</div>` +
        `</div><div class="email-body">${em.body}</div></div>` +
        `<p style="margin-bottom:8px;font-weight:600;color:var(--color-text-primary)">Select all applicable indicators:</p>`;
      const list = document.createElement('div');
      list.className = 'check-list';
      em.indicators.forEach(ind => {
        const lbl = document.createElement('label');
        lbl.className = 'check-item';
        const cb = document.createElement('input');
        cb.type = 'checkbox'; cb.name = em.id; cb.value = ind.id;
        lbl.append(cb, document.createTextNode(ind.label));
        list.appendChild(lbl);
      });
      box.appendChild(list);
      form.appendChild(box);
    });
  } else if (ex.id === 'incident-classification') {
    ex.incidents.forEach((inc, idx) => {
      const box = document.createElement('div');
      box.className = 'scenario-item';
      box.innerHTML = `<h3>Incident ${idx + 1}: ${inc.title}</h3><p>${inc.description}</p>`;
      const row = document.createElement('div');
      row.className = 'controls-row';
      [['type', 'Incident Type'], ['severity', 'Severity'], ['impact', 'Business Impact'], ['priority', 'Initial Priority']].forEach(([k, lblText]) => {
        const lbl = document.createElement('label'); lbl.className = 'field'; lbl.textContent = lblText;
        lbl.appendChild(makeSelect(`${inc.id}-${k}`, ex.options[k]));
        row.appendChild(lbl);
      });
      box.appendChild(row);
      form.appendChild(box);
    });
  } else if (ex.id === 'access-control') {
    ex.questions.forEach((q, idx) => {
      const box = document.createElement('div');
      box.className = 'scenario-item';
      box.innerHTML = `<h3>Scenario ${idx + 1}</h3><p>${q.prompt}</p>`;
      const grp = document.createElement('div');
      grp.className = 'yn-group';
      const hidden = document.createElement('input');
      hidden.type = 'hidden'; hidden.name = q.id; hidden.value = '';
      ['Yes', 'No'].forEach(choice => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'yn-btn'; b.textContent = choice;
        b.addEventListener('click', () => {
          hidden.value = choice;
          grp.querySelectorAll('.yn-btn').forEach(x => x.classList.toggle('selected', x === b));
        });
        grp.appendChild(b);
      });
      box.append(grp, hidden);
      form.appendChild(box);
    });
  }
}

document.getElementById('submitBtn').addEventListener('click', () => {
  if (!activeEx) return;
  const form = document.getElementById('wsForm');
  const fd = new FormData(form);
  let score = 0, total = 0;
  const details = [];

  if (activeEx.id === 'risk-identification') {
    total = activeEx.items.length * 2;
    activeEx.items.forEach((it, idx) => {
      const cOk = fd.get(`${it.id}-cat`) === it.expectedCategory;
      const sOk = fd.get(`${it.id}-sev`) === it.expectedSeverity;
      score += Number(cOk) + Number(sOk);
      details.push({
        ok: cOk && sOk,
        title: `Weakness ${idx + 1}`,
        expected: `${it.expectedCategory} · ${it.expectedSeverity}`,
        explanation: it.explanation,
      });
    });
  } else if (activeEx.id === 'risk-assessment') {
    total = activeEx.scenarios.length * 2;
    activeEx.scenarios.forEach((sc, idx) => {
      const lik = Number(fd.get(`${sc.id}-lik`)), imp = Number(fd.get(`${sc.id}-imp`));
      const band = (lik && imp) ? BAND_BY_SCORE[lik * imp] : 'Unselected';
      const bOk = band === sc.expectedBand;
      const tOk = fd.get(`${sc.id}-treat`) === sc.expectedTreatment;
      score += Number(bOk) + Number(tOk);
      details.push({
        ok: bOk && tOk,
        title: `Scenario ${idx + 1}: ${sc.title} (Your band: ${band})`,
        expected: `${sc.recommendedScore} · Treatment: ${sc.expectedTreatment}`,
        explanation: sc.explanation,
      });
    });
  } else if (activeEx.id === 'phishing-awareness') {
    total = activeEx.emails.length;
    activeEx.emails.forEach((em, idx) => {
      const expected = em.indicators.filter(i => i.isSuspicious).map(i => i.id).sort();
      const chosen = fd.getAll(em.id).sort();
      const ok = JSON.stringify(expected) === JSON.stringify(chosen);
      score += Number(ok);
      const expectedLabels = em.indicators.filter(i => i.isSuspicious).map(i => i.label).join('; ');
      details.push({
        ok,
        title: `Email ${idx + 1}: ${em.subject}`,
        expected: expectedLabels,
        explanation: em.explanation,
      });
    });
  } else if (activeEx.id === 'incident-classification') {
    const fields = ['type', 'severity', 'impact', 'priority'];
    total = activeEx.incidents.length * fields.length;
    activeEx.incidents.forEach((inc, idx) => {
      let hits = 0;
      fields.forEach(f => { if (fd.get(`${inc.id}-${f}`) === inc.expected[f]) hits++; });
      score += hits;
      details.push({
        ok: hits === fields.length,
        title: `Incident ${idx + 1}: ${inc.title} (${hits}/${fields.length} fields correct)`,
        expected: `${inc.expected.type} · ${inc.expected.severity} · ${inc.expected.impact} · ${inc.expected.priority}`,
        explanation: inc.explanation,
      });
    });
  } else if (activeEx.id === 'access-control') {
    total = activeEx.questions.length;
    activeEx.questions.forEach((q, idx) => {
      const ok = fd.get(q.id) === q.expected;
      score += Number(ok);
      details.push({
        ok,
        title: `Scenario ${idx + 1}`,
        expected: q.expected,
        explanation: q.explanation,
      });
    });
  }

  COMPLETED[activeEx.id] = { score, total };
  const pct = Math.round((score / total) * 100);
  const fb = document.getElementById('feedbackArea');
  fb.innerHTML =
    `<div class="feedback">` +
    `<div class="fb-head"><div class="fb-score">Score: ${score} / ${total} (${pct}%)</div>` +
    `<span class="badge ${pct === 100 ? 'b-done' : 'b-diff'}">${pct === 100 ? 'All Correct' : 'Review Explanations Below'}</span></div>` +
    details.map(d =>
      `<div class="fb-item ${d.ok ? 'ok' : 'err'}">` +
      `<strong>${d.ok ? '✓' : '✗'} ${d.title}</strong>` +
      `<div style="margin-top:3px;color:var(--color-text-muted)"><strong>Expected:</strong> ${d.expected}</div>` +
      `<div style="margin-top:4px;color:var(--color-text-secondary)">${d.explanation}</div>` +
      `</div>`
    ).join('') +
    `<div class="fb-lesson"><strong>Key Cybersecurity Lesson:</strong> ${activeEx.lesson}</div>` +
    `<div class="fb-doc"><strong>Suggested reading:</strong> <a href="${activeEx.docLink}">${activeEx.docTitle} →</a></div>` +
    `</div>`;
  fb.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
});

renderHub();
</script>
</body>
</html>
"""


def build():
    payload = get_playground_payload()
    html = (
        HTML_TEMPLATE
        .replace("__FONT_LINKS__", FONT_LINKS_HTML)
        .replace("__PRE_PAINT__", PRE_PAINT_THEME_SCRIPT)
        .replace("__SHARED_THEME_CSS__", SHARED_THEME_CSS)
        .replace("__EDITORIAL_CSS__", EDITORIAL_SURFACES_CSS)
        .replace("__AMBIENT_GRID__", AMBIENT_GRID_HTML)
        .replace("__THEME_BTN__", render_theme_button())
        .replace("__IC_PLAY__", icon("playground", 14))
        .replace("__NAV_LINKS__", render_nav_links("./playground.html"))
        .replace("__THEME_TOGGLE_JS__", render_theme_toggle_js())
        .replace("__PAYLOAD_JSON__", json.dumps(payload))
    )
    (DIST / "playground.html").write_text(html)
    (DOCS / "playground.html").write_text(html)
    print(f"dist/playground.html written ({len(html) // 1024} KB)")
    print(f"docs/playground.html written ({len(html) // 1024} KB)")


if __name__ == "__main__":
    build()

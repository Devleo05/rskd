#!/usr/bin/env python3
"""Render the RiskOps Cybersecurity Documentation & Knowledge Center
(dist/docs.html and docs/docs.html).
"""
import json
from pathlib import Path

from docs_content import REPO_URL, get_doc_groups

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
<title>Documentation &amp; Knowledge Center – RiskOps</title>
<meta name="description" content="Technical documentation for RiskOps: cybersecurity risk management, 5x5 risk assessment, remediation SLAs, exact KPI formulas, ISO/IEC 27001, NIST CSF, COBIT, and setup guide.">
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
  --color-success: #4f6d2c;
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
    --color-critical-bg: rgba(239, 68, 68, 0.14);
    --color-high: #f0b493;
    --color-warning: #f59e0b;
    --color-success: #c0f75b;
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
  --color-critical-bg: rgba(239, 68, 68, 0.14);
  --color-high: #f0b493;
  --color-warning: #f59e0b;
  --color-success: #c0f75b;
}

* { box-sizing: border-box; }
::selection { background: var(--color-primary-soft); color: var(--color-on-secondary); }
body {
  margin: 0;
  background: var(--color-background);
  color: var(--color-text-primary);
  font: 14.5px/1.65 system-ui, -apple-system, "Segoe UI", sans-serif;
}
a { color: var(--color-primary); }
a:focus-visible, button:focus-visible, input:focus-visible, summary:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

/* Top Navigation */
.topbar {
  position: sticky;
  top: 0;
  z-index: 60;
  background: var(--color-background);
  border-bottom: 1px solid var(--color-border);
}
.topbar-inner {
  max-width: 1360px;
  margin: 0 auto;
  padding: 10px 20px;
  display: flex;
  align-items: center;
  gap: 16px;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  font-size: 15.5px;
  color: var(--color-text-primary);
  text-decoration: none;
}
.brand-mark {
  display: inline-grid;
  place-items: center;
  width: 25px;
  height: 25px;
  border-radius: 6px;
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border: 1px solid var(--color-border-strong);
  font-size: 12.5px;
  font-weight: 800;
}
.top-links {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-left: auto;
}
.top-links a {
  text-decoration: none;
  color: var(--color-text-secondary);
  font-size: 13.5px;
  font-weight: 500;
}
.top-links a:hover, .top-links a.current { color: var(--color-primary); font-weight: 600; }
.top-btn {
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  border-radius: 8px;
  padding: 5px 11px;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
}
.top-btn:hover {
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}
#menuToggle { display: none; }

/* 3-Column Docs Shell */
.docs-shell {
  max-width: 1360px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 270px minmax(0, 1fr) 220px;
  gap: 28px;
  padding: 24px 20px 64px;
  align-items: start;
}

/* Sidebar */
.sidebar {
  position: sticky;
  top: 66px;
  max-height: calc(100vh - 86px);
  overflow-y: auto;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 10px;
  padding: 14px;
}
.search-box { position: relative; margin-bottom: 14px; }
.search-box input {
  width: 100%;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid var(--color-border);
  background: var(--color-background);
  color: var(--color-text-primary);
  font: inherit;
  font-size: 13px;
}
.search-box input::placeholder { color: var(--color-text-muted); }
.search-results {
  margin-top: 6px;
  border: 1px solid var(--color-border);
  border-radius: 8px;
  background: var(--color-surface);
  overflow: hidden;
  display: none;
}
.search-results.open { display: block; }
.search-hit {
  display: block;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  border: 0;
  border-bottom: 1px solid var(--color-grid);
  background: transparent;
  color: var(--color-text-primary);
  cursor: pointer;
  font: inherit;
  font-size: 12.5px;
}
.search-hit:last-child { border-bottom: 0; }
.search-hit:hover { background: var(--color-accent-tint); }
.search-hit small { display: block; color: var(--color-text-muted); font-size: 11px; }
.search-empty { padding: 8px 10px; font-size: 12px; color: var(--color-text-muted); }

.nav-group { margin-bottom: 10px; }
.nav-group summary {
  cursor: pointer;
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
  padding: 5px 6px;
  user-select: none;
}
.nav-group summary:hover { color: var(--color-primary); }
.nav-list { list-style: none; margin: 4px 0 0; padding: 0; }
.nav-link {
  display: block;
  padding: 6px 10px;
  border-radius: 6px;
  border-left: 2px solid transparent;
  text-decoration: none;
  color: var(--color-text-secondary);
  font-size: 13.5px;
  margin-bottom: 2px;
}
.nav-link:hover { background: var(--color-surface-hover); color: var(--color-text-primary); }
.nav-link.active {
  background: var(--color-accent-tint);
  border-left-color: var(--color-primary);
  color: var(--color-primary);
  font-weight: 600;
}

/* Main Article Area */
.article-wrap {
  min-width: 0;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 10px;
  padding: 28px 34px 32px;
}
.breadcrumbs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--color-text-muted);
  margin-bottom: 14px;
}
.breadcrumbs a { color: var(--color-text-secondary); text-decoration: none; }
.breadcrumbs a:hover { color: var(--color-primary); text-decoration: underline; }
.article-header {
  border-bottom: 1px solid var(--color-grid);
  padding-bottom: 16px;
  margin-bottom: 22px;
}
.article-header h1 {
  font-size: 28px;
  line-height: 1.2;
  letter-spacing: -0.02em;
  margin: 0 0 8px;
}
.article-summary { margin: 0; color: var(--color-text-secondary); font-size: 15px; }

.article-body h2 {
  font-size: 19px;
  margin: 28px 0 10px;
  padding-top: 8px;
  border-top: 1px solid var(--color-grid);
  scroll-margin-top: 76px;
}
.article-body h2:first-child { margin-top: 0; padding-top: 0; border-top: 0; }
.article-body h3 {
  font-size: 15.5px;
  margin: 20px 0 8px;
  scroll-margin-top: 76px;
}
.article-body p { margin: 0 0 14px; color: var(--color-text-secondary); }
.article-body ul, .article-body ol { margin: 0 0 16px; padding-left: 22px; color: var(--color-text-secondary); }
.article-body li { margin-bottom: 6px; }
.article-body strong { color: var(--color-text-primary); }
.article-body code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12.8px;
  background: var(--color-surface-elevated);
  color: var(--color-text-primary);
  padding: 1px 5px;
  border-radius: 4px;
}

/* Highlighted Formula Blocks */
.formula-block {
  background: var(--color-accent-tint);
  border: 1px solid var(--color-border);
  border-left: 4px solid var(--color-primary);
  border-radius: 0 8px 8px 0;
  padding: 12px 16px;
  margin: 14px 0 16px;
  overflow-x: auto;
}
.formula-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-primary);
  margin-bottom: 6px;
}
.formula-block code {
  background: transparent;
  padding: 0;
  font-size: 13px;
  line-height: 1.7;
}

/* Callouts */
.callout {
  background: var(--color-surface-elevated);
  border: 1px solid var(--color-border);
  border-left: 4px solid var(--color-primary);
  border-radius: 0 8px 8px 0;
  padding: 12px 16px;
  margin: 14px 0 16px;
  font-size: 13.5px;
  color: var(--color-text-secondary);
}
.callout-warn {
  background: var(--color-critical-bg);
  border-left-color: var(--color-critical);
  color: var(--color-text-primary);
}

/* Tables */
.article-body table {
  border-collapse: collapse;
  width: 100%;
  margin: 12px 0 18px;
  font-size: 13px;
}
.article-body th {
  text-align: left;
  color: var(--color-text-primary);
  background: var(--color-surface-elevated);
  border-bottom: 1px solid var(--color-grid);
  padding: 8px 10px;
}
.article-body td {
  border-bottom: 1px solid var(--color-grid);
  padding: 7px 10px;
  color: var(--color-text-secondary);
  vertical-align: top;
}

/* Code blocks with copy button */
.code-wrap { position: relative; margin: 12px 0 16px; }
.article-body pre {
  margin: 0;
  padding: 14px 16px;
  padding-right: 76px;
  background: var(--color-background);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  overflow-x: auto;
  font-size: 13px;
  line-height: 1.55;
}
.article-body pre code { background: transparent; padding: 0; }
.copy-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  border-radius: 6px;
  padding: 4px 9px;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.copy-btn:hover {
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}

/* Related & Prev/Next */
.related-box {
  margin-top: 28px;
  padding-top: 18px;
  border-top: 1px solid var(--color-grid);
}
.related-box h3 { font-size: 13px; color: var(--color-text-muted); text-transform: uppercase; letter-spacing: 0.04em; margin: 0 0 10px; }
.related-links { display: flex; flex-wrap: wrap; gap: 8px; }
.related-pill {
  display: inline-block;
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid var(--color-border);
  background: var(--color-background);
  color: var(--color-text-primary);
  text-decoration: none;
  font-size: 12.5px;
  font-weight: 500;
}
.related-pill:hover {
  background: var(--color-accent-tint);
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.pager {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid var(--color-grid);
}
.pager-card {
  display: block;
  padding: 12px 14px;
  border: 1px solid var(--color-border);
  border-radius: 8px;
  background: var(--color-background);
  text-decoration: none;
  color: var(--color-text-primary);
}
.pager-card:hover { border-color: var(--color-primary); background: var(--color-accent-tint); }
.pager-card small { display: block; font-size: 11.5px; color: var(--color-text-muted); margin-bottom: 2px; }
.pager-card strong { font-size: 13.5px; color: var(--color-primary); }
.pager-next { text-align: right; }

/* Right Table of Contents */
.toc {
  position: sticky;
  top: 66px;
  font-size: 12.5px;
  border-left: 1px solid var(--color-border);
  padding-left: 14px;
}
.toc-title {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
  margin: 0 0 8px;
}
.toc ul { list-style: none; margin: 0; padding: 0; }
.toc li { margin-bottom: 5px; }
.toc li.toc-h3 { padding-left: 10px; font-size: 12px; }
.toc a {
  text-decoration: none;
  color: var(--color-text-secondary);
}
.toc a:hover { color: var(--color-primary); }

/* Responsive */
@media (max-width: 1120px) {
  .docs-shell { grid-template-columns: 250px minmax(0, 1fr); }
  .toc { display: none; }
}
@media (max-width: 820px) {
  #menuToggle { display: inline-block; }
  .docs-shell { grid-template-columns: 1fr; padding: 16px 14px 48px; }
  .sidebar { position: static; max-height: none; display: none; }
  .sidebar.open { display: block; }
  .article-wrap { padding: 20px 18px 24px; }
  .pager { grid-template-columns: 1fr; }
  .pager-next { text-align: left; }
}
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <button id="menuToggle" class="top-btn" type="button" aria-expanded="false" aria-controls="docSidebar">Menu</button>
    <a class="brand" href="./index.html">
      <span class="brand-mark" aria-hidden="true">R</span>
      <span>RiskOps Docs</span>
    </a>
    <nav class="top-links" aria-label="Site navigation">
      <a href="./index.html">Home</a>
      <a href="./dashboard.html">Dashboard</a>
      <a href="./docs.html" class="current" aria-current="page">Documentation</a>
      <a href="./methodology.html">Methodology</a>
      <a href="./architecture.html">Architecture</a>
      <a href="./playground.html">Playground</a>
      <a href="__REPO_URL__" target="_blank" rel="noopener noreferrer">GitHub</a>
    </nav>
    <button id="themeBtn" class="top-btn" type="button" aria-label="Toggle color theme">Toggle theme</button>
  </div>
</header>

<div class="docs-shell">
  <aside id="docSidebar" class="sidebar" aria-label="Documentation navigation">
    <div class="search-box">
      <input id="docSearch" type="search" placeholder="Search documentation..." aria-label="Search documentation">
      <div id="searchResults" class="search-results" role="listbox" aria-label="Search results"></div>
    </div>
    <nav id="sidebarNav"></nav>
  </aside>

  <main class="article-wrap" id="articleMain">
    <nav class="breadcrumbs" id="breadcrumbs" aria-label="Breadcrumb"></nav>
    <div class="article-header">
      <h1 id="articleTitle"></h1>
      <p class="article-summary" id="articleSummary"></p>
    </div>
    <article class="article-body" id="articleBody"></article>
    <section class="related-box" id="relatedBox" aria-label="Related articles">
      <h3>Related articles</h3>
      <div class="related-links" id="relatedLinks"></div>
    </section>
    <nav class="pager" id="articlePager" aria-label="Article pagination"></nav>
  </main>

  <aside class="toc" aria-label="Table of contents">
    <div class="toc-title">On this page</div>
    <ul id="tocList"></ul>
  </aside>
</div>

<script>
const GROUPS = __GROUPS_JSON__;

const ARTICLES = [];
const ARTICLE_MAP = {};
GROUPS.forEach(g => {
  g.articles.forEach(a => {
    const plain = a.body.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
    const entry = { ...a, groupId: g.id, groupTitle: g.title, searchText: (a.title + ' ' + a.summary + ' ' + plain).toLowerCase() };
    ARTICLES.push(entry);
    ARTICLE_MAP[a.id] = entry;
  });
});

/* Theme toggle */
const root = document.documentElement;
document.getElementById('themeBtn').addEventListener('click', () => {
  const dark = getComputedStyle(root).colorScheme.includes('dark');
  root.dataset.theme = dark ? 'light' : 'dark';
});

/* Mobile sidebar drawer */
const sidebar = document.getElementById('docSidebar');
const menuToggle = document.getElementById('menuToggle');
menuToggle.addEventListener('click', () => {
  const open = sidebar.classList.toggle('open');
  menuToggle.setAttribute('aria-expanded', String(open));
});

/* Build sidebar navigation with expandable groups */
const sidebarNav = document.getElementById('sidebarNav');
GROUPS.forEach(g => {
  const det = document.createElement('details');
  det.className = 'nav-group';
  det.open = true;
  const sum = document.createElement('summary');
  sum.textContent = g.title;
  det.appendChild(sum);

  const ul = document.createElement('ul');
  ul.className = 'nav-list';
  g.articles.forEach(a => {
    const li = document.createElement('li');
    const link = document.createElement('a');
    link.className = 'nav-link';
    link.href = '#' + a.id;
    link.dataset.id = a.id;
    link.textContent = a.title;
    link.addEventListener('click', () => {
      sidebar.classList.remove('open');
      menuToggle.setAttribute('aria-expanded', 'false');
    });
    li.appendChild(link);
    ul.appendChild(li);
  });
  det.appendChild(ul);
  sidebarNav.appendChild(det);
});

/* Search */
const searchInput = document.getElementById('docSearch');
const searchResults = document.getElementById('searchResults');
searchInput.addEventListener('input', () => {
  const q = searchInput.value.trim().toLowerCase();
  searchResults.replaceChildren();
  if (!q) { searchResults.classList.remove('open'); return; }
  const hits = ARTICLES.filter(a => a.searchText.includes(q));
  if (!hits.length) {
    const empty = document.createElement('div');
    empty.className = 'search-empty';
    empty.textContent = 'No matching articles found.';
    searchResults.appendChild(empty);
  } else {
    hits.forEach(a => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'search-hit';
      btn.innerHTML = '<strong>' + a.title + '</strong><small>' + a.groupTitle + ' · ' + a.summary + '</small>';
      btn.addEventListener('click', () => {
        location.hash = a.id;
        searchInput.value = '';
        searchResults.classList.remove('open');
        sidebar.classList.remove('open');
      });
      searchResults.appendChild(btn);
    });
  }
  searchResults.classList.add('open');
});

/* Copy-code buttons */
function attachCopyButtons(container) {
  container.querySelectorAll('pre').forEach(pre => {
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'copy-btn';
    btn.textContent = 'Copy';
    btn.addEventListener('click', async () => {
      const code = pre.querySelector('code')?.textContent || pre.textContent;
      try {
        await navigator.clipboard.writeText(code.trim());
        btn.textContent = 'Copied!';
      } catch {
        btn.textContent = 'Copy failed';
      }
      setTimeout(() => { btn.textContent = 'Copy'; }, 1500);
    });
    wrap.appendChild(btn);
  });
}

/* Render active article */
function renderArticle(id) {
  const art = ARTICLE_MAP[id] || ARTICLES[0];
  const idx = ARTICLES.findIndex(a => a.id === art.id);

  // Active link highlight
  document.querySelectorAll('.nav-link').forEach(el => {
    const active = el.dataset.id === art.id;
    el.classList.toggle('active', active);
    if (active) {
      el.setAttribute('aria-current', 'page');
      const group = el.closest('details');
      if (group) group.open = true;
    } else {
      el.removeAttribute('aria-current');
    }
  });

  // Breadcrumbs
  const bc = document.getElementById('breadcrumbs');
  bc.innerHTML =
    '<a href="./index.html">Home</a> <span>/</span> ' +
    '<a href="#introduction">Documentation</a> <span>/</span> ' +
    '<span>' + art.groupTitle + '</span> <span>/</span> ' +
    '<strong style="color:var(--color-text-primary)">' + art.title + '</strong>';

  // Header & body
  document.getElementById('articleTitle').textContent = art.title;
  document.getElementById('articleSummary').textContent = art.summary;
  const bodyEl = document.getElementById('articleBody');
  bodyEl.innerHTML = art.body;
  attachCopyButtons(bodyEl);

  // Table of Contents
  const tocList = document.getElementById('tocList');
  tocList.replaceChildren();
  bodyEl.querySelectorAll('h2, h3').forEach(h => {
    if (!h.id) return;
    const li = document.createElement('li');
    if (h.tagName === 'H3') li.className = 'toc-h3';
    const a = document.createElement('a');
    a.href = 'javascript:void(0)';
    a.textContent = h.textContent;
    a.addEventListener('click', () => h.scrollIntoView({ behavior: 'smooth', block: 'start' }));
    li.appendChild(a);
    tocList.appendChild(li);
  });

  // Related articles
  const relBox = document.getElementById('relatedBox');
  const relLinks = document.getElementById('relatedLinks');
  relLinks.replaceChildren();
  const relIds = (art.related || []).filter(r => ARTICLE_MAP[r]);
  relBox.style.display = relIds.length ? 'block' : 'none';
  relIds.forEach(r => {
    const a = document.createElement('a');
    a.className = 'related-pill';
    a.href = '#' + r;
    a.textContent = ARTICLE_MAP[r].title + ' →';
    relLinks.appendChild(a);
  });

  // Previous / Next pagination
  const pager = document.getElementById('articlePager');
  pager.replaceChildren();
  const prev = idx > 0 ? ARTICLES[idx - 1] : null;
  const next = idx < ARTICLES.length - 1 ? ARTICLES[idx + 1] : null;
  if (prev) {
    const a = document.createElement('a');
    a.className = 'pager-card';
    a.href = '#' + prev.id;
    a.innerHTML = '<small>← Previous</small><strong>' + prev.title + '</strong>';
    pager.appendChild(a);
  } else {
    pager.appendChild(document.createElement('div'));
  }
  if (next) {
    const a = document.createElement('a');
    a.className = 'pager-card pager-next';
    a.href = '#' + next.id;
    a.innerHTML = '<small>Next →</small><strong>' + next.title + '</strong>';
    pager.appendChild(a);
  }

  document.title = art.title + ' – RiskOps Documentation';
  window.scrollTo({ top: 0, behavior: 'instant' });
}

function handleRoute() {
  const target = location.hash.replace(/^#/, '');
  renderArticle(target || 'introduction');
}
window.addEventListener('hashchange', handleRoute);
handleRoute();
</script>
</body>
</html>
"""


def build():
    groups = get_doc_groups()
    html = (
        HTML_TEMPLATE
        .replace("__GROUPS_JSON__", json.dumps(groups))
        .replace("__REPO_URL__", REPO_URL)
    )
    (DIST / "docs.html").write_text(html)
    (DOCS / "docs.html").write_text(html)
    print(f"dist/docs.html written ({len(html) // 1024} KB)")
    print(f"docs/docs.html written ({len(html) // 1024} KB)")


if __name__ == "__main__":
    build()

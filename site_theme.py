"""Centralized Dashboard UI design tokens, typography, unified topbar CSS,
and circular view-transition theme rules shared across all 4 pages of rskd.
"""

FONT_LINKS_HTML = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=IBM+Plex+Mono:wght@400;500;600&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">"""

# Shared CSS injected into all 4 pages (index, dashboard, docs, playground)
SHARED_THEME_CSS = r"""
:root {
  --font-serif: "Fraunces", Georgia, "Times New Roman", serif;
  --font-sans: "Space Grotesk", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --color-background: #0d0f12;
    --color-surface: #1b1d1a;
    --color-surface-elevated: #262924;
    --color-text-muted: #9ea690;
  }
}
:root[data-theme="dark"] {
  --color-background: #0d0f12;
  --color-surface: #1b1d1a;
  --color-surface-elevated: #262924;
  --color-text-muted: #9ea690;
}

/* Unified Dashboard Typography & Overflow Guard across all pages */
html, body { max-width: 100%; overflow-x: clip; }
[id], h1, h2, h3, h4, .ws-bar, #backBtn { scroll-margin-top: 76px; }
body { font-family: var(--font-sans); }
h1, h2 { font-family: var(--font-serif); letter-spacing: -0.02em; }
code, pre, td, .tile-value, .p-val, .m-cell, .step-meta, .formula-block code, .fb-score {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

/* Unified Top Navigation Bar (pixel-identical on Home, Dashboard, Docs, Playground) */
header.site-topbar,
.site-topbar {
  display: block;
  width: 100%;
  margin: 0;
  position: sticky;
  top: 0;
  z-index: 60;
  background: var(--color-background);
  border-bottom: 1px solid var(--color-border);
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.4;
}
.site-topbar-inner {
  max-width: 1180px;
  min-height: 56px;
  margin: 0 auto;
  padding: 8px 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.site-brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: 16px;
  line-height: 1;
  color: var(--color-text-primary);
  text-decoration: none;
  letter-spacing: -0.02em;
}
.site-brand-mark {
  display: inline-grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border: 1px solid var(--color-border);
  font-family: var(--font-mono);
  font-size: 12.5px;
  font-weight: 700;
}
.site-nav-links {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-left: auto;
  flex-wrap: wrap;
}
.site-nav-links a {
  text-decoration: none;
  color: var(--color-text-secondary);
  font-size: 13.5px;
  font-weight: 500;
  line-height: 1.2;
}
.site-nav-links a:hover,
.site-nav-links a.current {
  color: var(--color-primary);
  font-weight: 600;
}
.site-topbar #themeBtn {
  margin-left: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  border-radius: 8px;
  padding: 0;
  cursor: pointer;
  line-height: 1;
  box-shadow: none;
  flex-shrink: 0;
}
.site-topbar #themeBtn:hover {
  background: var(--color-secondary);
  color: var(--color-on-secondary);
  border-color: var(--color-border-strong);
}
.site-topbar #themeBtn:active {
  background: var(--color-secondary-hover);
  color: var(--color-on-secondary);
}
@media (max-width: 640px) {
  .site-topbar-inner { padding: 8px 14px; gap: 8px 12px; }
  .site-brand { order: 1; }
  .site-topbar #menuToggle { order: 0; }
  .site-topbar #themeBtn { order: 2; margin-left: auto; }
  .site-nav-links {
    order: 3;
    width: 100%;
    margin-left: 0;
    gap: 10px 16px;
    justify-content: space-between;
    border-top: 1px solid var(--color-border);
    padding-top: 8px;
  }
}

/* Unified Dashboard-style Clean Surfaces */
.card, .preview-card, .doc-panel, .planned-box, .sidebar, .article-wrap, .progress-card, .ex-card, .ws-card {
  border: 1px solid var(--color-border);
  border-radius: 10px;
  box-shadow: none;
}
.btn {
  border-radius: 8px;
  border: 1px solid var(--color-border);
  box-shadow: none;
}
.hero { background-image: none; }

/* Inline SVG icon alignment */
.icon { display: inline-block; vertical-align: -0.16em; flex-shrink: 0; }

/* Theme toggle icon swap (no flash) */
.theme-ic-sun { display: none; }
.theme-ic-moon { display: inline-flex; }
:root[data-theme="dark"] .theme-ic-sun { display: inline-flex; }
:root[data-theme="dark"] .theme-ic-moon { display: none; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .theme-ic-sun { display: inline-flex; }
  :root:not([data-theme="light"]) .theme-ic-moon { display: none; }
}

/* Circular View Transition for theme switch */
::view-transition-old(root),
::view-transition-new(root) {
  animation: none;
  mix-blend-mode: normal;
}
::view-transition-old(root) { z-index: 1; }
::view-transition-new(root) { z-index: 2; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
"""

"""Centralized editorial / subtle neo-brutalist design tokens, typography,
ambient isometric lattice background, and view-transition CSS for rskd.
"""

FONT_LINKS_HTML = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=IBM+Plex+Mono:wght@400;500;600&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">"""

AMBIENT_GRID_HTML = '<div class="ambient-grid" aria-hidden="true"></div>'

# Shared CSS injected into all 4 pages (tokens, fonts, theme-icon visibility, view transitions)
SHARED_THEME_CSS = r"""
:root {
  --font-serif: "Fraunces", Georgia, "Times New Roman", serif;
  --font-sans: "Space Grotesk", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --color-edge: #20221f;
  --color-line: #c4c9b7;
  --radius-sm: 4px;
  --radius-md: 5px;
  --shadow-card: 4px 4px 0 var(--color-edge);
  --shadow-btn: 2px 2px 0 var(--color-edge);
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --color-background: #0d0f12;
    --color-surface: #1b1d1a;
    --color-surface-elevated: #262924;
    --color-text-muted: #9ea690;
    --color-edge: #a3aa96;
    --color-line: #343832;
  }
}
:root[data-theme="dark"] {
  --color-background: #0d0f12;
  --color-surface: #1b1d1a;
  --color-surface-elevated: #262924;
  --color-text-muted: #9ea690;
  --color-edge: #a3aa96;
  --color-line: #343832;
}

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

/* Subtle repeating isometric lattice background */
.ambient-grid {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: -1;
  opacity: 0.32;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='32' viewBox='0 0 56 32'%3E%3Cpath d='M0 16 L28 0 L56 16 L28 32 Z' fill='none' stroke='%2320221f' stroke-opacity='0.14' stroke-width='0.9'/%3E%3C/svg%3E");
  background-size: 56px 32px;
}
:root[data-theme="dark"] .ambient-grid {
  opacity: 0.22;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='32' viewBox='0 0 56 32'%3E%3Cpath d='M0 16 L28 0 L56 16 L28 32 Z' fill='none' stroke='%23a3aa96' stroke-opacity='0.22' stroke-width='0.9'/%3E%3C/svg%3E");
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .ambient-grid {
    opacity: 0.22;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='32' viewBox='0 0 56 32'%3E%3Cpath d='M0 16 L28 0 L56 16 L28 32 Z' fill='none' stroke='%23a3aa96' stroke-opacity='0.22' stroke-width='0.9'/%3E%3C/svg%3E");
  }
}
@media (prefers-reduced-motion: reduce) {
  .ambient-grid { opacity: 0.16; }
  *, *::before, *::after { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
"""

# Editorial neo-brutalist surface & typography overrides (for index.html, docs.html, playground.html)
EDITORIAL_SURFACES_CSS = r"""
body { font-family: var(--font-sans); }
h1, h2 { font-family: var(--font-serif); letter-spacing: -0.02em; }
code, pre, .p-val, .m-cell, .step-meta, .formula-block code, .fb-score {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}
.nav, .topbar { border-bottom: 1.5px solid var(--color-edge); }
.brand-mark { border-radius: var(--radius-sm); border: 1.5px solid var(--color-edge); box-shadow: 2px 2px 0 var(--color-edge); }
.card, .preview-card, .doc-panel, .planned-box, .sidebar, .article-wrap, .progress-card, .ex-card, .ws-card, .feedback {
  border: 1.5px solid var(--color-edge);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-card);
}
.p-tile, .scenario-item, .email-box, .pager-card, .m-result-panel, .m-cmp-card, .m-diagram-box {
  border: 1px solid var(--color-edge);
  border-radius: var(--radius-sm);
}
.btn, #themeBtn, .top-btn, .copy-btn, .yn-btn, .m-scale-btn {
  border: 1.5px solid var(--color-edge);
  border-radius: var(--radius-sm);
  box-shadow: var(--shadow-btn);
  transition: transform 0.08s ease, box-shadow 0.08s ease, background-color 0.15s ease;
}
.btn:active, #themeBtn:active, .top-btn:active, .copy-btn:active, .yn-btn:active, .m-scale-btn:active {
  transform: translate(2px, 2px);
  box-shadow: none;
}
#themeBtn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
}
.badge, .eyebrow { border-radius: var(--radius-sm); border: 1px solid var(--color-edge); }
.hero { background-image: none; }
"""

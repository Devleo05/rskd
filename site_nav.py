"""Shared 4-page navigation bar, pre-paint theme script, and circular view-transition toggle for rskd."""
from site_icons import icon

REPO_URL = "https://github.com/Devleo05/rskd"
ISSUES_URL = f"{REPO_URL}/issues"

NAV_ITEMS = [
    ("Home", "./index.html"),
    ("Dashboard", "./dashboard.html"),
    ("Docs", "./docs.html"),
    ("Playground", "./playground.html"),
]

# Inline pre-paint script placed inside <head> on all 4 pages to prevent FOUC
PRE_PAINT_THEME_SCRIPT = """<script>
(function(){
  try {
    var saved = localStorage.getItem('rskd-theme');
    if (saved === 'light' || saved === 'dark') {
      document.documentElement.dataset.theme = saved;
    } else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
      document.documentElement.dataset.theme = 'dark';
    }
  } catch (e) {}
})();
</script>"""


def render_nav_links(active_href: str) -> str:
    """Render the 4 primary top-bar navigation links with active indicator."""
    links = []
    for label, href in NAV_ITEMS:
        if href == active_href:
            links.append(f'<a href="{href}" class="current" aria-current="page">{label}</a>')
        else:
            links.append(f'<a href="{href}">{label}</a>')
    return "\n      ".join(links)


def render_theme_button(extra_class: str = "") -> str:
    """Render the unified icon-only Sun/Moon theme toggle button across all 4 pages."""
    cls_attr = f' class="{extra_class}"' if extra_class else ""
    return (
        f'<button id="themeBtn"{cls_attr} type="button" aria-label="Toggle color theme" title="Toggle color theme">'
        f'<span class="theme-ic-sun">{icon("sun", 16)}</span>'
        f'<span class="theme-ic-moon">{icon("moon", 16)}</span>'
        f'</button>'
    )


def render_topbar(active_href: str, left_extra: str = "", brand_text: str = "rskd") -> str:
    """Render the exact same unified top navigation bar on all 4 pages."""
    return (
        '<header class="site-topbar">\n'
        '  <div class="site-topbar-inner">\n'
        f'    {left_extra}'
        '    <a class="site-brand" href="./index.html">\n'
        '      <span class="site-brand-mark" aria-hidden="true">r</span>\n'
        f'      <span>{brand_text}</span>\n'
        '    </a>\n'
        '    <nav class="site-nav-links" aria-label="Primary navigation">\n'
        f'      {render_nav_links(active_href)}\n'
        '    </nav>\n'
        f'    {render_theme_button()}\n'
        '  </div>\n'
        '</header>'
    )


def render_theme_toggle_js(on_change: str = "") -> str:
    """Render theme switcher JS with circular document.startViewTransition reveal
    and reduced-motion / unsupported-browser fallback.
    """
    cb = f"\n  {on_change}" if on_change else ""
    return f"""const root = document.documentElement;
const themeBtn = document.getElementById('themeBtn');
function applyTheme(next) {{
  root.dataset.theme = next;
  try {{ localStorage.setItem('rskd-theme', next); }} catch (e) {{}}{cb}
}}
themeBtn.addEventListener('click', (e) => {{
  const dark = getComputedStyle(root).colorScheme.includes('dark');
  const next = dark ? 'light' : 'dark';
  const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!document.startViewTransition || reduced) {{
    applyTheme(next);
    return;
  }}
  const rect = themeBtn.getBoundingClientRect();
  const x = (e && e.clientX) ? e.clientX : rect.left + rect.width / 2;
  const y = (e && e.clientY) ? e.clientY : rect.top + rect.height / 2;
  const endRadius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  const transition = document.startViewTransition(() => applyTheme(next));
  transition.ready.then(() => {{
    document.documentElement.animate(
      {{ clipPath: [`circle(0px at ${{x}}px ${{y}}px)`, `circle(${{endRadius}}px at ${{x}}px ${{y}}px)`] }},
      {{ duration: 420, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', pseudoElement: '::view-transition-new(root)' }}
    );
  }}).catch(() => {{}});
}});"""

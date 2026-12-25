"""Shared 4-page navigation, repository metadata, and theme persistence for rskd."""

REPO_URL = "https://github.com/Devleo05/rskd"
ISSUES_URL = f"{REPO_URL}/issues"

NAV_ITEMS = [
    ("Home", "./index.html"),
    ("Dashboard", "./dashboard.html"),
    ("Docs", "./docs.html"),
    ("Playground", "./playground.html"),
]

THEME_INIT_JS = """(function(){
  try {
    const saved = localStorage.getItem('rskd-theme');
    if (saved === 'light' || saved === 'dark') document.documentElement.dataset.theme = saved;
  } catch (e) {}
})();"""

THEME_TOGGLE_JS = """const root = document.documentElement;
try {
  const saved = localStorage.getItem('rskd-theme');
  if (saved === 'light' || saved === 'dark') root.dataset.theme = saved;
} catch (e) {}
document.getElementById('themeBtn').addEventListener('click', () => {
  const dark = getComputedStyle(root).colorScheme.includes('dark');
  const next = dark ? 'light' : 'dark';
  root.dataset.theme = next;
  try { localStorage.setItem('rskd-theme', next); } catch (e) {}
});"""


def render_nav_links(active_href: str) -> str:
    """Render the 4 primary top-bar navigation links with active indicator."""
    links = []
    for label, href in NAV_ITEMS:
        if href == active_href:
            links.append(f'<a href="{href}" class="current" aria-current="page">{label}</a>')
        else:
            links.append(f'<a href="{href}">{label}</a>')
    return "\n      ".join(links)

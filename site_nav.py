"""Shared navigation structure and repository metadata for all RiskOps static pages.

Single source of truth so navigation links are never duplicated across builders.
"""

REPO_URL = "https://github.com/Devleo05/cyber-risk-analysis"
ISSUES_URL = f"{REPO_URL}/issues"

NAV_ITEMS = [
    ("Home", "./index.html"),
    ("Dashboard", "./dashboard.html"),
    ("Documentation", "./docs.html"),
    ("Methodology", "./methodology.html"),
    ("Architecture", "./architecture.html"),
    ("Playground", "./playground.html"),
    ("About", "./about.html"),
]


def render_nav_links(active_href: str) -> str:
    """Render shared top-bar navigation links with active-page indicator."""
    links = []
    for label, href in NAV_ITEMS:
        if href == active_href:
            links.append(f'<a href="{href}" class="current" aria-current="page">{label}</a>')
        else:
            links.append(f'<a href="{href}">{label}</a>')
    return "\n      ".join(links)

from pathlib import Path
import re

import build_about
import site_nav


def test_shared_nav_includes_all_pages():
    hrefs = [href for _label, href in site_nav.NAV_ITEMS]
    for expected in (
        "./index.html",
        "./dashboard.html",
        "./docs.html",
        "./methodology.html",
        "./architecture.html",
        "./playground.html",
        "./about.html",
    ):
        assert expected in hrefs


def test_about_page_build_and_sections():
    build_about.build()
    for path in (Path("dist/about.html"), Path("docs/about.html")):
        assert path.exists() and path.stat().st_size > 0
        html = path.read_text()
        assert "About RiskOps" in html
        assert "Project Introduction" in html
        assert "Project Objectives" in html
        assert "Available Functionality" in html
        assert "Planned Enhancements" in html
        assert "Technology Stack" in html
        assert "Development Journey" in html
        assert "Repository &amp; Contributions" in html
        assert "https://github.com/Devleo05/cyber-risk-analysis" in html
        assert "https://github.com/Devleo05/cyber-risk-analysis/issues" in html
        assert "Maintainer &amp; Developer Information" in html
        assert "--color-background: #f5f3eb" in html
        assert not re.search(r"__[A-Z0-9_]+__", html)

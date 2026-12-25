from pathlib import Path
import pytest

from site_icons import ICON_PATHS, icon


def test_svg_icons_are_zero_dep_stroke_currentcolor():
    required = {
        "shield", "sun", "moon", "dashboard", "book", "playground",
        "heatmap", "target", "clock", "mail", "wrench", "check",
        "alert", "arrow-right", "search", "copy", "github", "terminal", "lock",
    }
    assert required.issubset(set(ICON_PATHS.keys()))
    for name in required:
        svg = icon(name, 16)
        assert 'viewBox="0 0 24 24"' in svg
        assert 'stroke="currentColor"' in svg
        assert 'stroke-width="1.85"' in svg
        assert 'aria-hidden="true"' in svg
    with pytest.raises(KeyError):
        icon("does-not-exist")


def test_all_four_pages_share_dashboard_ui_and_cross_page_nav():
    for folder in (Path("dist"), Path("docs")):
        for page in ("index.html", "dashboard.html", "docs.html", "playground.html"):
            html = (folder / page).read_text()
            # Unified Dashboard typography & theme switcher
            assert "localStorage.getItem('rskd-theme')" in html
            assert "startViewTransition" in html
            assert "Fraunces" in html
            assert "Space Grotesk" in html
            assert "IBM Plex Mono" in html
            assert 'viewBox="0 0 24 24"' in html
            # Identical cross-page topbar on all 4 pages (including dashboard.html)
            assert 'class="site-topbar"' in html
            assert 'href="./index.html"' in html
            assert 'href="./dashboard.html"' in html
            assert 'href="./docs.html"' in html
            assert 'href="./playground.html"' in html

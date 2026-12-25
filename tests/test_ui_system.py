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


def test_all_four_pages_have_pre_paint_and_view_transition():
    for folder in (Path("dist"), Path("docs")):
        for page in ("index.html", "dashboard.html", "docs.html", "playground.html"):
            html = (folder / page).read_text()
            assert "localStorage.getItem('rskd-theme')" in html
            assert "startViewTransition" in html
            assert "Fraunces" in html
            assert "Space Grotesk" in html
            assert "IBM Plex Mono" in html
            assert 'viewBox="0 0 24 24"' in html


def test_editorial_pages_have_ambient_grid_and_hard_shadows():
    for folder in (Path("dist"), Path("docs")):
        for page in ("index.html", "docs.html", "playground.html"):
            html = (folder / page).read_text()
            assert 'class="ambient-grid"' in html
            assert "4px 4px 0 var(--color-edge)" in html
            assert "2px 2px 0 var(--color-edge)" in html

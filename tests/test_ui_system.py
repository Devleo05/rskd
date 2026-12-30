from pathlib import Path
import re
import shutil
import subprocess
import tempfile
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
            # Identical cross-page topbar and icon-only Sun/Moon theme button on all 4 pages
            assert 'class="site-topbar"' in html
            assert 'aria-label="Toggle color theme" title="Toggle color theme"' in html
            assert 'class="theme-ic-sun"' in html
            assert 'class="theme-ic-moon"' in html
            assert "<span>Theme</span>" not in html
            assert 'href="./index.html"' in html
            assert 'href="./dashboard.html"' in html
            assert 'href="./docs.html"' in html
            assert 'href="./playground.html"' in html


def test_all_inline_scripts_have_valid_javascript_syntax():
    script_re = re.compile(r"<script(?:\s[^>]*)?>(.*?)</script>", re.DOTALL | re.IGNORECASE)
    node_bin = shutil.which("node")

    for page in ("index.html", "dashboard.html", "docs.html", "playground.html"):
        html = (Path("dist") / page).read_text(encoding="utf-8")
        scripts = [m.group(1) for m in script_re.finditer(html) if m.group(1).strip()]
        assert scripts, f"Expected inline scripts in {page}"

        for idx, js in enumerate(scripts):
            # Guard against unescaped literal newlines inside split('...') calls
            assert "split('\n')" not in js, f"Unescaped newline in split() in {page} script #{idx}"
            if node_bin:
                with tempfile.NamedTemporaryFile("w", suffix=".js", delete=True, encoding="utf-8") as tmp:
                    tmp.write(js)
                    tmp.flush()
                    res = subprocess.run(
                        [node_bin, "--check", tmp.name],
                        capture_output=True,
                        text=True,
                    )
                    assert res.returncode == 0, f"JS syntax error in {page} script #{idx}:\n{res.stderr}"

from pathlib import Path
import re

import build_landing
import site_nav


def test_shared_nav_has_four_core_pages():
    assert len(site_nav.NAV_ITEMS) == 4
    hrefs = [href for _label, href in site_nav.NAV_ITEMS]
    assert hrefs == ["./index.html", "./dashboard.html", "./docs.html", "./playground.html"]


def test_landing_preview_metrics_from_csv():
    m = build_landing.load_preview_metrics()
    assert m["n_risks"] == 60
    assert m["n_findings"] > 0
    assert m["n_campaigns"] == 12
    assert 0 <= m["sla_now"] <= 100
    assert m["mttr_high_now"] > 0
    assert 0 <= m["click_now"] <= 100
    assert m["plat_now"] >= 0
    assert len(m["heat"]) == 5 and all(len(row) == 5 for row in m["heat"])
    assert sum(sum(row) for row in m["heat"]) == m["n_risks"]


def test_landing_page_build_and_links():
    build_landing.build()
    for path in (Path("dist/index.html"), Path("docs/index.html")):
        assert path.exists() and path.stat().st_size > 0
        html = path.read_text()
        assert "rskd – Cybersecurity Risk Intelligence" in html
        assert "Identify risks. Quantify threats. Strengthen security." in html
        assert 'href="./dashboard.html"' in html
        assert 'href="./docs.html"' in html
        assert "ISO/IEC 27001" in html
        assert "NIST Cybersecurity Framework" in html
        assert "COBIT" in html
        assert "does not claim formal certification" in html
        assert "--color-background: #f5f3eb" in html
        assert not re.search(r"__[A-Z0-9_]+__", html)
    assert Path("dist/dashboard.html").exists()
    assert Path("docs/dashboard.html").exists()

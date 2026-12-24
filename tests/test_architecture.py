from pathlib import Path
import re

import build_architecture


def test_all_documented_paths_exist():
    paths = build_architecture.verify_documented_paths()
    assert len(paths) >= 10
    for rel, _desc in paths:
        assert Path(rel).exists()


def test_architecture_page_build_and_sections():
    build_architecture.build()
    for path in (Path("dist/architecture.html"), Path("docs/architecture.html")):
        assert path.exists() and path.stat().st_size > 0
        html = path.read_text()
        assert "Technical Architecture &amp; Engineering" in html
        assert "<svg " in html
        assert "Data Flow Pipeline" in html
        assert "Project Structure" in html
        assert "KPI Calculation Engine" in html
        assert "age_bucket" in html and "risk_band" in html and "tile_status" in html
        assert "Testing Architecture" in html
        assert "Planned — Not Yet Implemented" in html
        assert "REST API" in html and "PostgreSQL" in html and "Docker Deployment" in html
        assert 'href="./dashboard.html"' in html
        assert 'href="./methodology.html"' in html
        assert "--color-background: #f5f3eb" in html
        assert not re.search(r"__[A-Z0-9_]+__", html)

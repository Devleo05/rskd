from pathlib import Path
import re

import build_methodology
from kpis import risk_band


def test_matrix_model_matches_kpis_risk_band():
    model = build_methodology.build_matrix_model()
    assert len(model["cells"]) == 25
    assert sum(model["counts"].values()) == 25
    # Verify exact boundary classifications against kpis.risk_band
    assert model["bandByScore"][1] == risk_band(1) == "Low"
    assert model["bandByScore"][6] == risk_band(6) == "Low"
    assert model["bandByScore"][8] == risk_band(8) == "Medium"
    assert model["bandByScore"][12] == risk_band(12) == "Medium"
    assert model["bandByScore"][15] == risk_band(15) == "High"
    assert model["bandByScore"][25] == risk_band(25) == "High"
    for cell in model["cells"]:
        assert cell["score"] == cell["likelihood"] * cell["impact"]
        assert cell["band"] == risk_band(cell["score"])


def test_methodology_page_build_and_sections():
    build_methodology.build()
    for path in (Path("dist/methodology.html"), Path("docs/methodology.html")):
        assert path.exists() and path.stat().st_size > 0
        html = path.read_text()
        assert "Cybersecurity Risk Methodology" in html
        assert 'id="likBtns"' in html
        assert 'id="impBtns"' in html
        assert 'id="matrixGrid"' in html
        assert "Inherent vs. Residual Risk" in html
        assert "Risk Treatment Lifecycle" in html
        assert "KPI Methodology" in html
        assert 'href="./dashboard.html"' in html
        assert 'href="./docs.html"' in html
        assert "--color-background: #f5f3eb" in html
        assert not re.search(r"__[A-Z0-9_]+__", html)

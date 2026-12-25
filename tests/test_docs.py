from pathlib import Path
import re

import build_docs
from docs_content import build_matrix_model, get_doc_groups, verify_documented_paths
from kpis import risk_band


def test_doc_groups_cover_all_required_articles():
    groups = get_doc_groups()
    article_ids = [a["id"] for g in groups for a in g["articles"]]
    expected = {
        "introduction",
        "risk-management",
        "risk-assessment",
        "risk-remediation",
        "security-kpis",
        "framework-iso27001",
        "framework-nist-csf",
        "framework-cobit",
        "getting-started",
        "faq",
        "interactive-methodology",
        "technical-architecture",
    }
    assert expected.issubset(set(article_ids))
    id_set = set(article_ids)
    for g in groups:
        for a in g["articles"]:
            for rel in a.get("related", []):
                assert rel in id_set


def test_integrated_matrix_matches_kpis_risk_band():
    model = build_matrix_model()
    assert len(model["cells"]) == 25
    assert sum(model["counts"].values()) == 25
    assert model["bandByScore"][1] == risk_band(1) == "Low"
    assert model["bandByScore"][6] == risk_band(6) == "Low"
    assert model["bandByScore"][8] == risk_band(8) == "Medium"
    assert model["bandByScore"][12] == risk_band(12) == "Medium"
    assert model["bandByScore"][15] == risk_band(15) == "High"
    assert model["bandByScore"][25] == risk_band(25) == "High"


def test_documented_architecture_paths_exist():
    paths = verify_documented_paths()
    assert len(paths) >= 10
    for rel, _desc in paths:
        assert Path(rel).exists()


def test_docs_build_and_interactive_features():
    build_docs.build()
    for path in (Path("dist/docs.html"), Path("docs/docs.html")):
        assert path.exists() and path.stat().st_size > 0
        html = path.read_text()
        assert "Documentation &amp; Knowledge Center" in html
        assert 'id="docSearch"' in html
        assert 'id="tocList"' in html
        assert 'id="breadcrumbs"' in html
        assert 'id="articlePager"' in html
        assert "initMethodologyWidgets" in html
        assert "<svg " in html
        assert "formula-block" in html
        assert 'href="./dashboard.html"' in html
        assert 'href="./index.html"' in html
        assert 'href="./playground.html"' in html
        assert "--color-background: #f5f3eb" in html
        assert not re.search(r"__[A-Z0-9_]+__", html)

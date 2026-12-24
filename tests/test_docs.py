from pathlib import Path
import re

import build_docs
from docs_content import get_doc_groups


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
    }
    assert expected.issubset(set(article_ids))
    # Verify related links resolve to real article IDs
    id_set = set(article_ids)
    for g in groups:
        for a in g["articles"]:
            for rel in a.get("related", []):
                assert rel in id_set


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
        assert 'class="copy-btn"' in html or "btn.className = 'copy-btn'" in html
        assert "formula-block" in html
        assert 'href="./dashboard.html"' in html
        assert 'href="./index.html"' in html
        assert "--color-background: #f5f3eb" in html
        assert not re.search(r"__[A-Z0-9_]+__", html)

from pathlib import Path
import re

import build_playground
import playground_scenarios as ps
from kpis import risk_band


def test_risk_identification_evaluation():
    perfect = {
        "ri-1": {"category": "Unpatched Vulnerability", "severity": "High"},
        "ri-2": {"category": "Identity & Access", "severity": "High"},
        "ri-3": {"category": "Data Exposure", "severity": "High"},
        "ri-4": {"category": "Availability & Recovery", "severity": "Medium"},
    }
    res = ps.evaluate_risk_identification(perfect)
    assert res["score"] == res["total"] == 8
    assert all(d["correct"] for d in res["details"])

    partial = {"ri-1": {"category": "Unpatched Vulnerability", "severity": "Low"}}
    res2 = ps.evaluate_risk_identification(partial)
    assert res2["score"] == 1
    assert not res2["details"][0]["correct"]


def test_risk_assessment_evaluation_uses_kpis_risk_band():
    perfect = {
        "ra-1": {"likelihood": 4, "impact": 5, "treatment": "Mitigate"},
        "ra-2": {"likelihood": 3, "impact": 3, "treatment": "Avoid"},
        "ra-3": {"likelihood": 1, "impact": 2, "treatment": "Accept"},
    }
    res = ps.evaluate_risk_assessment(perfect)
    assert res["score"] == res["total"] == 6
    assert res["details"][0]["computedBand"] == risk_band(20) == "High"
    assert res["details"][1]["computedBand"] == risk_band(9) == "Medium"
    assert res["details"][2]["computedBand"] == risk_band(2) == "Low"

    wrong = {"ra-1": {"likelihood": 1, "impact": 1, "treatment": "Accept"}}
    res_w = ps.evaluate_risk_assessment(wrong)
    assert res_w["score"] == 0


def test_phishing_evaluation():
    perfect = {
        "ph-1": ["domain", "urgency", "attachment", "link"],
        "ph-2": ["benign"],
    }
    res = ps.evaluate_phishing(perfect)
    assert res["score"] == res["total"] == 2

    wrong = {"ph-1": ["domain"], "ph-2": ["domain"]}
    res_w = ps.evaluate_phishing(wrong)
    assert res_w["score"] == 0


def test_incident_classification_evaluation():
    perfect = {
        "inc-1": {
            "type": "Ransomware / Malware",
            "severity": "Critical",
            "impact": "Severe Operational Disruption",
            "priority": "P1 – Immediate Containment",
        },
        "inc-2": {
            "type": "Unauthorized Access Attempt",
            "severity": "Low",
            "impact": "Minimal / No Compromise",
            "priority": "P3 – Standard Monitoring",
        },
    }
    res = ps.evaluate_incident(perfect)
    assert res["score"] == res["total"] == 8


def test_access_control_evaluation():
    perfect = {"ac-1": "No", "ac-2": "No", "ac-3": "No"}
    res = ps.evaluate_access_control(perfect)
    assert res["score"] == res["total"] == 3

    wrong = {"ac-1": "Yes", "ac-2": "No", "ac-3": "Yes"}
    res_w = ps.evaluate_access_control(wrong)
    assert res_w["score"] == 1


def test_playground_build_and_safety():
    build_playground.build()
    for path in (Path("dist/playground.html"), Path("docs/playground.html")):
        assert path.exists() and path.stat().st_size > 0
        html = path.read_text()
        assert "Interactive Cybersecurity Playground" in html
        assert "Risk Identification Simulation" in html
        assert "Risk Assessment Challenge" in html
        assert "Phishing Awareness Simulation" in html
        assert "Incident Classification Exercise" in html
        assert "Access Control & RBAC Scenarios" in html
        assert 'href="./dashboard.html"' in html
        assert 'href="./docs.html"' in html
        assert "--color-background: #f5f3eb" in html
        assert not re.search(r"__[A-Z0-9_]+__", html)

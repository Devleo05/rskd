from pathlib import Path
import subprocess
import sys

import run


def test_build_scripts_exist():
    for script in run.BUILD_SCRIPTS:
        assert (Path(__file__).parent.parent / script).exists()


def test_run_build_only_pipeline():
    res = subprocess.run(
        [sys.executable, "run.py", "--build-only", "--skip-data", "--skip-tests"],
        cwd=Path(__file__).parent.parent,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Build and verification complete." in res.stdout
    for page in ("index.html", "dashboard.html", "docs.html", "methodology.html", "architecture.html", "playground.html", "about.html"):
        assert (Path("dist") / page).exists()

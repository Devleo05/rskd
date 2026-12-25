#!/usr/bin/env python3
"""Single-command automated startup launcher for RiskOps.

Bootstraps the virtual environment and dependencies (if needed), generates
sample data, builds all 7 static pages into dist/ and docs/, runs pytest,
and serves dist/ on a local HTTP server with automatic browser launch.

Usage:
    python3 run.py                # Full pipeline + serve & open browser
    python3 run.py --build-only   # Build all pages and run tests, then exit
    python3 run.py --port 8080    # Serve on a specific port (auto-increments if busy)
    python3 run.py --skip-data    # Keep custom data/*.csv exports intact
"""
import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import webbrowser

ROOT = Path(__file__).parent.resolve()
VENV_DIR = ROOT / "venv"
DIST_DIR = ROOT / "dist"

BUILD_SCRIPTS = [
    "build_dashboard.py",
    "build_landing.py",
    "build_docs.py",
    "build_methodology.py",
    "build_architecture.py",
    "build_playground.py",
    "build_about.py",
]


def venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run_step(cmd: list[str], label: str) -> None:
    print(f"\n==> {label}")
    subprocess.run(cmd, cwd=ROOT, check=True)


def ensure_venv_and_deps() -> Path:
    py = venv_python()
    if not py.exists():
        run_step([sys.executable, "-m", "venv", str(VENV_DIR)], "Creating virtual environment (venv/)")
    check = subprocess.run(
        [str(py), "-c", "import pandas, pytest"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if check.returncode != 0:
        run_step(
            [str(py), "-m", "pip", "install", "-q", "-r", "requirements.txt", "pytest"],
            "Installing dependencies (pandas, pytest)",
        )
    return py


def find_open_port(start_port: int, host: str = "127.0.0.1") -> int:
    for port in range(start_port, start_port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex((host, port)) != 0:
                return port
    return start_port


def serve_dist(port: int, open_browser: bool) -> None:
    host = "127.0.0.1"
    chosen_port = find_open_port(port, host)
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(DIST_DIR))
    server = ThreadingHTTPServer((host, chosen_port), handler)
    base_url = f"http://{host}:{chosen_port}"

    print("\n" + "=" * 60)
    print("RiskOps is ready!")
    print(f"  Landing Page  : {base_url}/index.html")
    print(f"  KPI Dashboard : {base_url}/dashboard.html")
    print(f"  Documentation : {base_url}/docs.html")
    print(f"  Methodology   : {base_url}/methodology.html")
    print(f"  Architecture  : {base_url}/architecture.html")
    print(f"  Playground    : {base_url}/playground.html")
    print(f"  About         : {base_url}/about.html")
    print("Press Ctrl+C to stop the server.")
    print("=" * 60)

    if open_browser:
        def _open():
            time.sleep(0.4)
            webbrowser.open(f"{base_url}/index.html")
        threading.Thread(target=_open, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build, test, and run RiskOps in one command.")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")), help="Local server port (default: 8000)")
    parser.add_argument("--build-only", action="store_true", help="Run pipeline and exit without starting the HTTP server")
    parser.add_argument("--no-open", action="store_true", help="Start the server without opening a browser tab")
    parser.add_argument("--skip-data", action="store_true", help="Skip generate_data.py (keep custom data/*.csv)")
    parser.add_argument("--skip-tests", action="store_true", help="Skip running pytest")
    args = parser.parse_args(argv)

    py = ensure_venv_and_deps()

    if not args.skip_data:
        run_step([str(py), "generate_data.py"], "Generating deterministic demo data")

    for script in BUILD_SCRIPTS:
        run_step([str(py), script], f"Building {script}")

    if not args.skip_tests:
        run_step([str(py), "-m", "pytest", "tests/", "-q"], "Running automated test suite")

    if args.build_only:
        print("\nBuild and verification complete.")
        return 0

    serve_dist(args.port, open_browser=not args.no_open)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

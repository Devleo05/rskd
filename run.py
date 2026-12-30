#!/usr/bin/env python3
"""Single-command automated startup launcher for rskd.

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
    "build_playground.py",
]


def venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run_step(cmd: list[str], label: str, env: dict[str, str] | None = None) -> None:
    print(f"\n==> {label}")
    subprocess.run(cmd, cwd=ROOT, check=True, env=env)


def run_ingestion_step(
    py: Path,
    ingest_path: Path,
    fmt: str,
    staged_findings: Path,
    quarantine_path: Path,
) -> None:
    """Run IngestionPipeline inside the venv and stage normalized findings CSV."""
    code = (
        "import sys; from pathlib import Path; "
        "from ingestion import IngestionPipeline, get_adapter; "
        "from normalization import events_to_findings_df; "
        "adapter = get_adapter(sys.argv[1], sys.argv[2]); "
        "report = IngestionPipeline(adapter, quarantine_path=sys.argv[4]).run(); "
        "df = events_to_findings_df(report.events); "
        "out = Path(sys.argv[3]); out.parent.mkdir(parents=True, exist_ok=True); "
        "df.to_csv(out, index=False); "
        "print(f'Ingested {report.source_name}: raw={report.raw_count} valid={report.valid_count} "
        "deduped={report.deduplicated_count} rejected={report.rejected_count}')"
    )
    run_step(
        [str(py), "-c", code, fmt, str(ingest_path.resolve()), str(staged_findings), str(quarantine_path)],
        f"Ingesting {ingest_path.name} ({fmt})",
    )


def ensure_venv_and_deps() -> Path:
    py = venv_python()
    if not py.exists():
        run_step([sys.executable, "-m", "venv", str(VENV_DIR)], "Creating virtual environment (venv/)")
    check = subprocess.run(
        [str(py), "-c", "import pandas, pydantic, httpx, pytest"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if check.returncode != 0:
        run_step(
            [str(py), "-m", "pip", "install", "-q", "-r", "requirements.txt", "pytest"],
            "Installing dependencies (pandas, pydantic, httpx, pytest)",
        )
    return py


def find_open_port(start_port: int, host: str = "127.0.0.1") -> int:
    for port in range(start_port, start_port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex((host, port)) != 0:
                return port
    return start_port


class _StaticHandler(SimpleHTTPRequestHandler):
    """Static file handler that responds cleanly to /api/health without 404 log noise."""

    def do_GET(self) -> None:
        if self.path.split("?", 1)[0] == "/api/health":
            payload = b'{"status":"static"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        super().do_GET()


def serve_dist(port: int, open_browser: bool) -> None:
    host = "127.0.0.1"
    chosen_port = find_open_port(port, host)
    handler = functools.partial(_StaticHandler, directory=str(DIST_DIR))
    server = ThreadingHTTPServer((host, chosen_port), handler)
    base_url = f"http://{host}:{chosen_port}"

    print("\n" + "=" * 60)
    print("rskd is ready! (Static offline mode)")
    print(f"  Home          : {base_url}/index.html")
    print(f"  Dashboard     : {base_url}/dashboard.html")
    print(f"  Docs          : {base_url}/docs.html")
    print(f"  Playground    : {base_url}/playground.html")
    print("  Tip: run `./start.sh --live` for interactive API + AI mode.")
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


def serve_live_api(py: Path, port: int, open_browser: bool, db_path: Path | None = None) -> None:
    """Start the live FastAPI + Uvicorn server serving both dist/ UI and /api/*."""
    check = subprocess.run(
        [str(py), "-c", "import fastapi, uvicorn"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if check.returncode != 0:
        run_step(
            [str(py), "-m", "pip", "install", "-q", "-r", "requirements-server.txt"],
            "Installing live server dependencies (fastapi, uvicorn)",
        )

    host = "127.0.0.1"
    chosen_port = find_open_port(port, host)
    base_url = f"http://{host}:{chosen_port}"
    env = os.environ.copy()
    if db_path is not None:
        env["RSKD_DB_PATH"] = str(db_path.resolve())

    print("\n" + "=" * 60)
    print("rskd LIVE interactive server is starting!")
    print(f"  Dashboard (Live) : {base_url}/dashboard.html")
    print(f"  Home             : {base_url}/index.html")
    print(f"  Docs             : {base_url}/docs.html")
    print(f"  Playground       : {base_url}/playground.html")
    print(f"  API Swagger UI   : {base_url}/api/docs")
    print("Press Ctrl+C to stop the server.")
    print("=" * 60)

    if open_browser:
        def _open():
            time.sleep(1.0)
            webbrowser.open(f"{base_url}/dashboard.html")
        threading.Thread(target=_open, daemon=True).start()

    try:
        subprocess.run(
            [str(py), "-m", "uvicorn", "api:app", "--host", host, "--port", str(chosen_port)],
            cwd=ROOT,
            env=env,
            check=False,
        )
    except KeyboardInterrupt:
        print("\nLive server stopped.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build, test, and run rskd in one command.")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")), help="Local server port (default: 8000)")
    parser.add_argument("--build-only", action="store_true", help="Run pipeline and exit without starting the HTTP server")
    parser.add_argument("--no-open", action="store_true", help="Start the server without opening a browser tab")
    parser.add_argument("--skip-data", action="store_true", help="Skip generate_data.py (keep custom data/*.csv)")
    parser.add_argument("--skip-tests", action="store_true", help="Skip running pytest")
    parser.add_argument("--ingest", type=str, default=None, help="Path to security event file to ingest and normalize")
    parser.add_argument(
        "--format",
        dest="ingest_format",
        choices=["csv", "json", "syslog", "splunk", "sentinel", "qradar"],
        default=None,
        help="Input format for --ingest (csv, json, syslog, splunk, sentinel, or qradar)",
    )
    parser.add_argument(
        "--quarantine",
        type=str,
        default=None,
        help="Quarantine JSONL path for rejected records (default: dist/quarantine.jsonl)",
    )
    parser.add_argument(
        "--db",
        type=str,
        default=None,
        help="SQLite database path; builders read from SQLite instead of CSVs (seeded if empty)",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Start the interactive FastAPI + SQLite live server (serving UI + /api/*)",
    )
    args = parser.parse_args(argv)

    if args.ingest and not args.ingest_format:
        parser.error("--format is required when --ingest is specified")
    if args.ingest_format and not args.ingest:
        parser.error("--ingest is required when --format is specified")

    py = ensure_venv_and_deps()

    if not args.skip_data and not args.db:
        run_step([str(py), "generate_data.py"], "Generating deterministic demo data")

    build_env: dict[str, str] | None = None
    if args.db:
        db_resolved = Path(args.db).resolve()
        build_env = os.environ.copy()
        build_env["RSKD_DB_PATH"] = str(db_resolved)
        if not db_resolved.exists():
            seed_code = (
                "import sys; from storage import RiskRepository; "
                "counts = RiskRepository(sys.argv[1]).seed_from_csv_dir('data'); "
                "print('Seeded SQLite DB:', counts)"
            )
            run_step([str(py), "-c", seed_code, str(db_resolved)], f"Initializing SQLite DB ({db_resolved.name})")

    if args.ingest:
        quarantine_path = Path(args.quarantine) if args.quarantine else (DIST_DIR / "quarantine.jsonl")
        if args.db:
            db_ingest_code = (
                "import sys; from ingestion import IngestionPipeline, get_adapter; "
                "from storage import RiskRepository; "
                "adapter = get_adapter(sys.argv[1], sys.argv[2]); "
                "report = IngestionPipeline(adapter, quarantine_path=sys.argv[4]).run(); "
                "repo = RiskRepository(sys.argv[3]); "
                "repo.upsert_events(report.events); repo.record_ingestion_run(report); "
                "print(f'Ingested into SQLite ({report.source_name}): raw={report.raw_count} "
                "valid={report.valid_count} deduped={report.deduplicated_count} rejected={report.rejected_count}')"
            )
            run_step(
                [str(py), "-c", db_ingest_code, args.ingest_format, str(Path(args.ingest).resolve()), str(Path(args.db).resolve()), str(quarantine_path)],
                f"Ingesting {Path(args.ingest).name} into SQLite ({args.ingest_format})",
            )
        else:
            staged_findings = DIST_DIR / ".ingested_findings.csv"
            run_ingestion_step(py, Path(args.ingest), args.ingest_format, staged_findings, quarantine_path)
            build_env = os.environ.copy()
            build_env["RSKD_FINDINGS_CSV"] = str(staged_findings)

    for script in BUILD_SCRIPTS:
        run_step([str(py), script], f"Building {script}", env=build_env)

    if not args.skip_tests:
        run_step([str(py), "-m", "pytest", "tests/", "-q"], "Running automated test suite")

    if args.build_only:
        print("\nBuild and verification complete.")
        return 0

    if args.live:
        serve_live_api(
            py,
            args.port,
            open_browser=not args.no_open,
            db_path=Path(args.db) if args.db else None,
        )
        return 0

    serve_dist(args.port, open_browser=not args.no_open)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

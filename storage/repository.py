"""SQLite persistence layer (PostgreSQL-portable SQL) for rskd."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any, Iterable, Mapping

import pandas as pd

from ingestion.base_adapter import IngestionPipeline, IngestionReport
from ingestion.csv_adapter import CsvAdapter
from normalization.canonical_schema import CanonicalSecurityEvent, events_to_findings_df
from normalization.deduplicator import compute_fingerprint
from normalization.severity_mapper import SEVERITY_RANK

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS canonical_events (
    fingerprint TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    source TEXT NOT NULL,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    source_ip TEXT,
    destination_ip TEXT,
    timestamp TEXT NOT NULL,
    asset TEXT NOT NULL,
    description TEXT NOT NULL,
    risk_score REAL NOT NULL,
    status TEXT,
    opened TEXT,
    due TEXT,
    closed TEXT,
    owner TEXT,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    occurrence_count INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS risks (
    id TEXT PRIMARY KEY,
    asset TEXT NOT NULL,
    threat TEXT NOT NULL,
    vulnerability TEXT NOT NULL,
    iso_ref TEXT NOT NULL,
    likelihood INTEGER NOT NULL,
    impact INTEGER NOT NULL,
    inherent_score INTEGER NOT NULL,
    owner TEXT NOT NULL,
    treatment TEXT NOT NULL,
    controls TEXT NOT NULL,
    residual_likelihood INTEGER NOT NULL,
    residual_impact INTEGER NOT NULL,
    residual_score INTEGER NOT NULL,
    status TEXT NOT NULL,
    next_review TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS phishing_campaigns (
    campaign_date TEXT PRIMARY KEY,
    sent INTEGER NOT NULL,
    clicked INTEGER NOT NULL,
    reported INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS patch_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_class TEXT NOT NULL,
    patch_released TEXT NOT NULL,
    patch_applied TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    run_at TEXT NOT NULL,
    raw_count INTEGER NOT NULL,
    valid_count INTEGER NOT NULL,
    rejected_count INTEGER NOT NULL,
    deduplicated_count INTEGER NOT NULL
);
"""


def _iso_or_none(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class RiskRepository:
    """SQLite-backed store for canonical events, risks, campaigns, patches, and runs."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    # ---------------------------------------------------- Canonical Events ---

    def upsert_events(self, events: Iterable[CanonicalSecurityEvent]) -> int:
        """Idempotently upsert CanonicalSecurityEvents keyed by SHA-256 fingerprint."""
        count = 0
        with self._connect() as conn:
            for ev in events:
                fp = ev.fingerprint or compute_fingerprint(ev)
                ts_iso = _iso_or_none(ev.timestamp)
                first_iso = _iso_or_none(ev.first_seen or ev.timestamp)
                last_iso = _iso_or_none(ev.last_seen or ev.timestamp)
                opened_iso = _iso_or_none(ev.opened)
                due_iso = _iso_or_none(ev.due)
                closed_iso = _iso_or_none(ev.closed)

                existing = conn.execute(
                    "SELECT * FROM canonical_events WHERE fingerprint = ?", (fp,)
                ).fetchone()

                if existing is None:
                    conn.execute(
                        """
                        INSERT INTO canonical_events (
                            fingerprint, event_id, source, event_type, severity,
                            source_ip, destination_ip, timestamp, asset, description,
                            risk_score, status, opened, due, closed, owner,
                            first_seen, last_seen, occurrence_count
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            fp, ev.event_id, ev.source, ev.event_type, ev.severity,
                            ev.source_ip, ev.destination_ip, ts_iso, ev.asset, ev.description,
                            ev.risk_score, ev.status, opened_iso, due_iso, closed_iso, ev.owner,
                            first_iso, last_iso, ev.occurrence_count,
                        ),
                    )
                else:
                    # Merge: keep higher severity/risk_score, widen first_seen/last_seen
                    existing_sev = existing["severity"]
                    merged_sev = (
                        ev.severity
                        if SEVERITY_RANK.get(ev.severity, 0) > SEVERITY_RANK.get(existing_sev, 0)
                        else existing_sev
                    )
                    merged_score = max(float(existing["risk_score"]), float(ev.risk_score))
                    merged_first = min(existing["first_seen"], first_iso) if first_iso else existing["first_seen"]
                    merged_last = max(existing["last_seen"], last_iso) if last_iso else existing["last_seen"]
                    merged_status = ev.status or existing["status"]
                    merged_closed = closed_iso or existing["closed"]
                    merged_owner = ev.owner or existing["owner"]
                    merged_due = existing["due"] or due_iso
                    merged_opened = existing["opened"] or opened_iso
                    merged_src = existing["source_ip"] or ev.source_ip
                    merged_dst = existing["destination_ip"] or ev.destination_ip
                    merged_occ = int(existing["occurrence_count"]) + int(ev.occurrence_count)

                    conn.execute(
                        """
                        UPDATE canonical_events SET
                            severity = ?, risk_score = ?, source_ip = ?, destination_ip = ?,
                            status = ?, opened = ?, due = ?, closed = ?, owner = ?,
                            first_seen = ?, last_seen = ?, occurrence_count = ?
                        WHERE fingerprint = ?
                        """,
                        (
                            merged_sev, merged_score, merged_src, merged_dst,
                            merged_status, merged_opened, merged_due, merged_closed, merged_owner,
                            merged_first, merged_last, merged_occ, fp,
                        ),
                    )
                count += 1
        return count

    def list_events(
        self,
        *,
        severity: str | None = None,
        source: str | None = None,
    ) -> list[CanonicalSecurityEvent]:
        clauses: list[str] = []
        params: list[Any] = []
        if severity:
            clauses.append("severity = ?")
            params.append(severity)
        if source:
            clauses.append("source = ?")
            params.append(source)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM canonical_events{where} ORDER BY timestamp DESC", params
            ).fetchall()
        return [CanonicalSecurityEvent.model_validate(dict(r)) for r in rows]

    # --------------------------------------------------------------- Risks ---

    def upsert_risk(self, risk: Mapping[str, Any]) -> dict[str, Any]:
        lik = int(risk["likelihood"])
        imp = int(risk["impact"])
        r_lik = int(risk["residual_likelihood"])
        r_imp = int(risk["residual_impact"])
        row = {
            "id": str(risk["id"]).strip(),
            "asset": str(risk["asset"]).strip(),
            "threat": str(risk["threat"]).strip(),
            "vulnerability": str(risk.get("vulnerability", "")).strip(),
            "iso_ref": str(risk.get("iso_ref", "")).strip(),
            "likelihood": lik,
            "impact": imp,
            "inherent_score": int(risk.get("inherent_score", lik * imp)),
            "owner": str(risk.get("owner", "Unassigned")).strip(),
            "treatment": str(risk.get("treatment", "Mitigate")).strip(),
            "controls": str(risk.get("controls", "")).strip(),
            "residual_likelihood": r_lik,
            "residual_impact": r_imp,
            "residual_score": int(risk.get("residual_score", r_lik * r_imp)),
            "status": str(risk.get("status", "Open")).strip(),
            "next_review": str(risk.get("next_review", "")).strip(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO risks (
                    id, asset, threat, vulnerability, iso_ref, likelihood, impact,
                    inherent_score, owner, treatment, controls, residual_likelihood,
                    residual_impact, residual_score, status, next_review
                ) VALUES (
                    :id, :asset, :threat, :vulnerability, :iso_ref, :likelihood, :impact,
                    :inherent_score, :owner, :treatment, :controls, :residual_likelihood,
                    :residual_impact, :residual_score, :status, :next_review
                )
                ON CONFLICT(id) DO UPDATE SET
                    asset=excluded.asset, threat=excluded.threat,
                    vulnerability=excluded.vulnerability, iso_ref=excluded.iso_ref,
                    likelihood=excluded.likelihood, impact=excluded.impact,
                    inherent_score=excluded.inherent_score, owner=excluded.owner,
                    treatment=excluded.treatment, controls=excluded.controls,
                    residual_likelihood=excluded.residual_likelihood,
                    residual_impact=excluded.residual_impact,
                    residual_score=excluded.residual_score,
                    status=excluded.status, next_review=excluded.next_review
                """,
                row,
            )
        return row

    def list_risks(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM risks ORDER BY residual_score DESC, id ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    # ---------------------------------------------- Campaigns & Patching ---

    def upsert_phishing_campaign(
        self, campaign_date: str, sent: int, clicked: int, reported: int
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO phishing_campaigns (campaign_date, sent, clicked, reported)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(campaign_date) DO UPDATE SET
                    sent=excluded.sent, clicked=excluded.clicked, reported=excluded.reported
                """,
                (str(campaign_date), int(sent), int(clicked), int(reported)),
            )

    def insert_patch_events(self, rows: Iterable[Mapping[str, Any]], *, replace: bool = False) -> int:
        items = list(rows)
        with self._connect() as conn:
            if replace:
                conn.execute("DELETE FROM patch_events")
            conn.executemany(
                "INSERT INTO patch_events (asset_class, patch_released, patch_applied) VALUES (?, ?, ?)",
                [
                    (str(r["asset_class"]), str(r["patch_released"]), str(r["patch_applied"]))
                    for r in items
                ],
            )
        return len(items)

    # ---------------------------------------------------- Ingestion Runs ---

    def record_ingestion_run(self, report: IngestionReport) -> int:
        run_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO ingestion_runs (
                    source_name, run_at, raw_count, valid_count, rejected_count, deduplicated_count
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    report.source_name,
                    run_at,
                    report.raw_count,
                    report.valid_count,
                    report.rejected_count,
                    report.deduplicated_count,
                ),
            )
            return int(cur.lastrowid or 0)

    def list_ingestion_runs(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM ingestion_runs ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    # ---------------------------------------- CSV Seeding & DF Projection ---

    def seed_from_csv_dir(self, data_dir: Path | str) -> dict[str, int]:
        """Populate SQLite tables from an rskd data/*.csv directory."""
        base = Path(data_dir)
        counts: dict[str, int] = {}

        risks_path = base / "risks.csv"
        if risks_path.exists():
            risks_df = pd.read_csv(risks_path)
            for row in risks_df.to_dict(orient="records"):
                self.upsert_risk(row)
            counts["risks"] = len(risks_df)

        findings_path = base / "findings.csv"
        if findings_path.exists():
            report = IngestionPipeline(CsvAdapter(findings_path)).run()
            self.upsert_events(report.events)
            self.record_ingestion_run(report)
            counts["events"] = len(report.events)

        phishing_path = base / "phishing.csv"
        if phishing_path.exists():
            phish_df = pd.read_csv(phishing_path)
            for row in phish_df.to_dict(orient="records"):
                self.upsert_phishing_campaign(
                    str(row["campaign_date"]), int(row["sent"]), int(row["clicked"]), int(row["reported"])
                )
            counts["phishing"] = len(phish_df)

        patching_path = base / "patching.csv"
        if patching_path.exists():
            patch_df = pd.read_csv(patching_path)
            counts["patching"] = self.insert_patch_events(patch_df.to_dict(orient="records"), replace=True)

        return counts

    def load_dataframes(self) -> dict[str, pd.DataFrame]:
        """Load all 4 analytics DataFrames from SQLite for analytics.compute_dashboard_metrics()."""
        risk_cols = [
            "id", "asset", "threat", "vulnerability", "iso_ref", "likelihood", "impact",
            "inherent_score", "owner", "treatment", "controls", "residual_likelihood",
            "residual_impact", "residual_score", "status", "next_review",
        ]
        risk_rows = self.list_risks()
        risks_df = pd.DataFrame(risk_rows, columns=risk_cols) if risk_rows else pd.DataFrame(columns=risk_cols)

        events = self.list_events()
        findings_df = events_to_findings_df(events)

        with self._connect() as conn:
            phish_rows = [dict(r) for r in conn.execute(
                "SELECT campaign_date, sent, clicked, reported FROM phishing_campaigns ORDER BY campaign_date ASC"
            ).fetchall()]
            patch_rows = [dict(r) for r in conn.execute(
                "SELECT asset_class, patch_released, patch_applied FROM patch_events"
            ).fetchall()]

        phishing_df = (
            pd.DataFrame(phish_rows, columns=["campaign_date", "sent", "clicked", "reported"])
            if phish_rows
            else pd.DataFrame(columns=["campaign_date", "sent", "clicked", "reported"])
        )
        if not phishing_df.empty:
            phishing_df["campaign_date"] = pd.to_datetime(phishing_df["campaign_date"], errors="coerce")

        patching_df = (
            pd.DataFrame(patch_rows, columns=["asset_class", "patch_released", "patch_applied"])
            if patch_rows
            else pd.DataFrame(columns=["asset_class", "patch_released", "patch_applied"])
        )
        if not patching_df.empty:
            patching_df["patch_released"] = pd.to_datetime(patching_df["patch_released"], errors="coerce")
            patching_df["patch_applied"] = pd.to_datetime(patching_df["patch_applied"], errors="coerce")

        return {
            "risks": risks_df,
            "findings": findings_df,
            "phishing": phishing_df,
            "patching": patching_df,
        }

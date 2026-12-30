"""Abstract adapter interface and shared normalization/dedup ingestion pipeline."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from normalization.canonical_schema import CanonicalSecurityEvent
from normalization.deduplicator import deduplicate_events
from normalization.field_mapper import FieldMappingConfig, map_record
from normalization.validator import RejectedRecord, validate_records


class BaseAdapter(ABC):
    """Base contract for file-based, log-based, and API-based security data adapters."""

    source_name: str = "unknown"

    @abstractmethod
    def load(self) -> list[dict[str, Any]]:
        """Load raw vendor records from the underlying file, stream, or API."""

    def fetch(self) -> list[dict[str, Any]]:
        """Alias for ``load()`` for API/pull-oriented adapters."""
        return self.load()

    @abstractmethod
    def get_mapping_config(self) -> FieldMappingConfig:
        """Return the FieldMappingConfig for this adapter's raw records."""

    def to_canonical_raw(self, record: Mapping[str, Any]) -> dict[str, Any]:
        """Optional vendor-specific pre-extraction hook before field mapping."""
        return dict(record)


@dataclass
class IngestionReport:
    """Structured result of running an IngestionPipeline."""

    source_name: str
    raw_count: int
    valid_count: int
    rejected_count: int
    deduplicated_count: int
    events: list[CanonicalSecurityEvent] = field(default_factory=list)
    rejected: list[RejectedRecord] = field(default_factory=list)
    quarantine_path: Path | None = None


class IngestionPipeline:
    """Executes: adapter -> field_mapper -> severity_mapper -> validator -> deduplicator."""

    def __init__(
        self,
        adapter: BaseAdapter,
        *,
        quarantine_path: Path | str | None = None,
        existing_events: Iterable[CanonicalSecurityEvent] | None = None,
    ) -> None:
        self.adapter = adapter
        self.quarantine_path = Path(quarantine_path) if quarantine_path else None
        self.existing_events = list(existing_events) if existing_events is not None else None

    def run(self) -> IngestionReport:
        raw_records = self.adapter.load()
        config = self.adapter.get_mapping_config()

        mapped_candidates: list[dict[str, Any]] = []
        pre_rejected: list[RejectedRecord] = []

        for idx, raw in enumerate(raw_records):
            try:
                prepped = self.adapter.to_canonical_raw(raw)
                mapped = map_record(prepped, config)
                mapped_candidates.append(mapped)
            except Exception as exc:
                pre_rejected.append(
                    RejectedRecord(
                        index=idx,
                        raw_record=dict(raw),
                        errors=[
                            {
                                "field": "_mapping",
                                "message": str(exc),
                                "type": type(exc).__name__,
                            }
                        ],
                    )
                )

        validation = validate_records(mapped_candidates)
        all_rejected = pre_rejected + validation.rejected

        deduped = deduplicate_events(validation.valid, existing=self.existing_events)

        written_quarantine: Path | None = None
        if self.quarantine_path is not None and all_rejected:
            self.quarantine_path.parent.mkdir(parents=True, exist_ok=True)
            with self.quarantine_path.open("w", encoding="utf-8") as fh:
                for rej in all_rejected:
                    fh.write(json.dumps(rej.to_dict(), default=str) + "\n")
            written_quarantine = self.quarantine_path

        return IngestionReport(
            source_name=self.adapter.source_name,
            raw_count=len(raw_records),
            valid_count=validation.valid_count,
            rejected_count=len(all_rejected),
            deduplicated_count=len(deduped),
            events=deduped,
            rejected=all_rejected,
            quarantine_path=written_quarantine,
        )

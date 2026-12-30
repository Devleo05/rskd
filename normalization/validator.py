"""Batch validator separating valid CanonicalSecurityEvents from quarantined rejects."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from pydantic import ValidationError

from normalization.canonical_schema import CanonicalSecurityEvent


@dataclass
class RejectedRecord:
    """A malformed record quarantined with structured validation error details."""

    index: int
    raw_record: dict[str, Any]
    errors: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "raw_record": self.raw_record,
            "errors": self.errors,
        }


@dataclass
class ValidationResult:
    """Outcome of validating a batch of candidate security records."""

    valid: list[CanonicalSecurityEvent] = field(default_factory=list)
    rejected: list[RejectedRecord] = field(default_factory=list)

    @property
    def total_count(self) -> int:
        return len(self.valid) + len(self.rejected)

    @property
    def valid_count(self) -> int:
        return len(self.valid)

    @property
    def rejected_count(self) -> int:
        return len(self.rejected)


def validate_records(records: Iterable[Mapping[str, Any]]) -> ValidationResult:
    """Validate candidate dicts against CanonicalSecurityEvent without aborting on errors."""
    result = ValidationResult()
    for idx, rec in enumerate(records):
        raw_copy = dict(rec)
        try:
            event = CanonicalSecurityEvent.model_validate(raw_copy)
            result.valid.append(event)
        except ValidationError as exc:
            structured_errors = [
                {
                    "field": ".".join(str(part) for part in err.get("loc", ())),
                    "message": err.get("msg", "Validation error"),
                    "type": err.get("type", "value_error"),
                }
                for err in exc.errors()
            ]
            result.rejected.append(
                RejectedRecord(index=idx, raw_record=raw_copy, errors=structured_errors)
            )
    return result

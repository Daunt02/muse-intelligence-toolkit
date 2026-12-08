"""Research evidence contracts and normalization.

Pure, standard-library-only helpers: normalize caller-supplied capture
records into typed, provenance-carrying evidence. This module performs
no I/O and no network access; inputs are treated as untrusted data.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

__all__ = [
    "CaptureMetadata",
    "Citation",
    "Evidence",
    "Source",
    "normalize_evidence",
]


@dataclass(frozen=True)
class Source:
    """An evidence source: a named origin and where it lives."""

    name: str
    locator: str


@dataclass(frozen=True)
class CaptureMetadata:
    """When and by whom a piece of evidence was captured."""

    captured_at: str
    capturer: str


@dataclass(frozen=True)
class Citation:
    """Provenance for one cited location within a source."""

    source: Source
    locator: str
    anchor: str | None = None


@dataclass(frozen=True)
class Evidence:
    """One normalized piece of research evidence with provenance.

    An observation only: it never grants authorization, never triggers
    execution, and never changes authorization state.
    """

    source: Source
    citation: Citation
    capture: CaptureMetadata
    content_hash: str
    media_type: str
    confidence: float | None = None


def _required(mapping: Mapping[str, object], key: str, field: str) -> object:
    if key not in mapping:
        raise ValueError(f"{field}.{key}: missing required field")
    return mapping[key]


def _require_mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field}: expected a mapping")
    return value


def _require_str(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field}: expected a string")
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field}: must not be empty")
    return stripped


def _optional_str(value: object, field: str) -> str | None:
    if value is None:
        return None
    return _require_str(value, field)


def _require_source(value: object, field: str) -> Source:
    mapping = _require_mapping(value, field)
    return Source(
        name=_require_str(_required(mapping, "name", field), f"{field}.name"),
        locator=_require_str(_required(mapping, "locator", field), f"{field}.locator"),
    )


def _validate_iso8601(value: str, field: str) -> None:
    try:
        datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field}: not an ISO-8601 timestamp") from None


def _require_capture(value: object, field: str) -> CaptureMetadata:
    mapping = _require_mapping(value, field)
    captured_at = _require_str(_required(mapping, "captured_at", field), f"{field}.captured_at")
    _validate_iso8601(captured_at, f"{field}.captured_at")
    return CaptureMetadata(
        captured_at=captured_at,
        capturer=_require_str(_required(mapping, "capturer", field), f"{field}.capturer"),
    )


def _require_citation(value: object, field: str, default_source: Source) -> Citation:
    mapping = _require_mapping(value, field)
    if "source" in mapping and mapping["source"] is not None:
        source = _require_source(mapping["source"], f"{field}.source")
    else:
        source = default_source
    return Citation(
        source=source,
        locator=_require_str(_required(mapping, "locator", field), f"{field}.locator"),
        anchor=_optional_str(mapping.get("anchor"), f"{field}.anchor"),
    )


def _content_bytes(value: object, field: str) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, str):
        return value.encode("utf-8")
    raise ValueError(f"{field}: expected bytes or str")


def _confidence(value: object, field: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field}: expected a number between 0.0 and 1.0")
    confidence = float(value)
    if not 0.0 <= confidence <= 1.0:
        raise ValueError(f"{field}: out of range (0.0-1.0)")
    return confidence


def normalize_evidence(record: Mapping[str, object]) -> Evidence:
    """Normalize one caller-supplied capture record into Evidence.

    Pure function: no I/O, no network access. Raises ValueError naming
    the offending field for missing fields, wrong types, empty strings,
    non-ISO-8601 timestamps, and out-of-range confidence. Confidence is
    never synthesized: absent means None.
    """
    source = _require_source(_required(record, "source", "record"), "record.source")
    capture = _require_capture(_required(record, "capture", "record"), "record.capture")
    citation = _require_citation(_required(record, "citation", "record"), "record.citation", source)
    content = _content_bytes(_required(record, "content", "record"), "record.content")
    media_type = _require_str(_required(record, "media_type", "record"), "record.media_type")
    confidence = _confidence(record.get("confidence"), "record.confidence")
    return Evidence(
        source=source,
        citation=citation,
        capture=capture,
        content_hash=hashlib.sha256(content).hexdigest(),
        media_type=media_type,
        confidence=confidence,
    )

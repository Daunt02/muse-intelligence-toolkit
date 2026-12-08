"""Unit tests for research evidence normalization (R1)."""

import hashlib
from dataclasses import FrozenInstanceError

import pytest

from muse_intelligence.research import (
    CaptureMetadata,
    Citation,
    Evidence,
    Source,
    normalize_evidence,
)

CONTENT = "The quick brown fox jumps over the lazy dog."
CONTENT_HASH = hashlib.sha256(CONTENT.encode("utf-8")).hexdigest()


def _valid_record() -> dict[str, object]:
    return {
        "source": {"name": "Example Source", "locator": "https://example.invalid/docs"},
        "citation": {"locator": "section-2"},
        "capture": {"captured_at": "2026-12-07T23:59:00Z", "capturer": "r1-fixture"},
        "content": CONTENT,
        "media_type": "text/plain",
        "confidence": 0.9,
    }


def test_valid_record_normalizes() -> None:
    evidence = normalize_evidence(_valid_record())
    assert evidence == Evidence(
        source=Source(name="Example Source", locator="https://example.invalid/docs"),
        citation=Citation(
            source=Source(name="Example Source", locator="https://example.invalid/docs"),
            locator="section-2",
        ),
        capture=CaptureMetadata(captured_at="2026-12-07T23:59:00Z", capturer="r1-fixture"),
        content_hash=CONTENT_HASH,
        media_type="text/plain",
        confidence=0.9,
    )


def test_whitespace_is_stripped() -> None:
    record = _valid_record()
    record["media_type"] = "  text/plain\n"
    assert normalize_evidence(record).media_type == "text/plain"


def test_confidence_absent_is_none() -> None:
    record = _valid_record()
    del record["confidence"]
    assert normalize_evidence(record).confidence is None


@pytest.mark.parametrize("value", [0.0, 1.0, 1, 0])
def test_confidence_boundaries(value: float) -> None:
    record = _valid_record()
    record["confidence"] = value
    assert normalize_evidence(record).confidence == float(value)


def test_bytes_and_str_content_hash_equal() -> None:
    as_text = normalize_evidence(_valid_record())
    record = _valid_record()
    record["content"] = CONTENT.encode("utf-8")
    as_bytes = normalize_evidence(record)
    assert as_text.content_hash == as_bytes.content_hash == CONTENT_HASH


def test_duplicate_content_same_hash_different_source() -> None:
    first = normalize_evidence(_valid_record())
    record = _valid_record()
    record["source"] = {
        "name": "Other Source",
        "locator": "https://example.invalid/other",
    }
    second = normalize_evidence(record)
    assert first.content_hash == second.content_hash
    assert first.source != second.source


def test_normalize_is_deterministic() -> None:
    assert normalize_evidence(_valid_record()) == normalize_evidence(_valid_record())


def test_evidence_is_frozen() -> None:
    evidence = normalize_evidence(_valid_record())
    with pytest.raises(FrozenInstanceError):
        evidence.media_type = "text/html"  # type: ignore[misc]


@pytest.mark.parametrize("field", ["source", "citation", "capture", "content", "media_type"])
def test_missing_required_field_raises(field: str) -> None:
    record = _valid_record()
    del record[field]
    with pytest.raises(ValueError, match=f"record.{field}"):
        normalize_evidence(record)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("source", {"locator": "https://example.invalid/docs"}),
        ("source", {"name": "Example Source"}),
        ("citation", {}),
        ("capture", {"captured_at": "2026-12-07T23:59:00Z"}),
    ],
)
def test_missing_nested_field_raises(field: str, value: object) -> None:
    record = _valid_record()
    record[field] = value
    with pytest.raises(ValueError, match="missing required field"):
        normalize_evidence(record)


def test_empty_string_raises() -> None:
    record = _valid_record()
    record["source"] = {"name": "   ", "locator": "https://example.invalid/docs"}
    with pytest.raises(ValueError, match="record.source.name"):
        normalize_evidence(record)


def test_wrong_type_raises() -> None:
    record = _valid_record()
    record["source"] = {"name": 42, "locator": "https://example.invalid/docs"}
    with pytest.raises(ValueError, match="record.source.name"):
        normalize_evidence(record)
    record = _valid_record()
    record["content"] = 42
    with pytest.raises(ValueError, match="record.content"):
        normalize_evidence(record)


@pytest.mark.parametrize("value", [1.5, -0.1, "high", True, float("nan")])
def test_bad_confidence_raises(value: object) -> None:
    record = _valid_record()
    record["confidence"] = value
    with pytest.raises(ValueError, match="record.confidence"):
        normalize_evidence(record)


def test_bad_timestamp_raises() -> None:
    record = _valid_record()
    record["capture"] = {"captured_at": "not-a-date", "capturer": "r1-fixture"}
    with pytest.raises(ValueError, match="captured_at"):
        normalize_evidence(record)


def test_citation_explicit_source_and_anchor() -> None:
    record = _valid_record()
    record["citation"] = {
        "source": {"name": "Original Source", "locator": "https://example.invalid/orig"},
        "locator": "page-4",
        "anchor": "paragraph-1",
    }
    evidence = normalize_evidence(record)
    assert evidence.citation.source == Source(
        name="Original Source", locator="https://example.invalid/orig"
    )
    assert evidence.citation.locator == "page-4"
    assert evidence.citation.anchor == "paragraph-1"
    assert evidence.source != evidence.citation.source


def test_citation_anchor_defaults_to_none() -> None:
    assert normalize_evidence(_valid_record()).citation.anchor is None

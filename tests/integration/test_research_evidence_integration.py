"""Integration test: research evidence round-trip from controlled fixtures (R1)."""

import hashlib
import json
from pathlib import Path

import pytest

from muse_intelligence.research import normalize_evidence

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "sample-evidence" / "records.json"

CONTENT = "The quick brown fox jumps over the lazy dog."


def _load_records() -> dict[str, dict[str, object]]:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_valid_fixture_record_round_trips() -> None:
    evidence = normalize_evidence(_load_records()["valid"])
    assert evidence.source.name == "Example Source"
    assert evidence.source.locator == "https://example.invalid/docs"
    assert evidence.citation.locator == "section-2"
    assert evidence.citation.anchor == "paragraph-3"
    assert evidence.citation.source == evidence.source
    assert evidence.capture.captured_at == "2026-12-07T23:59:00Z"
    assert evidence.capture.capturer == "r1-fixture"
    assert evidence.media_type == "text/plain"
    assert evidence.confidence == 0.9
    assert evidence.content_hash == hashlib.sha256(CONTENT.encode("utf-8")).hexdigest()


def test_no_confidence_fixture_has_none_confidence() -> None:
    evidence = normalize_evidence(_load_records()["no-confidence"])
    assert evidence.confidence is None


def test_missing_field_fixture_raises() -> None:
    with pytest.raises(ValueError, match="record.media_type"):
        normalize_evidence(_load_records()["missing-media-type"])


def test_out_of_range_fixture_raises() -> None:
    with pytest.raises(ValueError, match="record.confidence"):
        normalize_evidence(_load_records()["confidence-out-of-range"])


def test_duplicate_content_fixtures_share_hash() -> None:
    records = _load_records()
    first = normalize_evidence(records["duplicate-content-a"])
    second = normalize_evidence(records["duplicate-content-b"])
    valid = normalize_evidence(records["valid"])
    assert first.content_hash == second.content_hash == valid.content_hash
    assert first.source != second.source

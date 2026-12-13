"""Integration test: GitHub observation round-trip from controlled fixtures (G1)."""

import json
from pathlib import Path

import pytest

from muse_intelligence.github import (
    normalize_commit,
    normalize_repository,
    normalize_workflow_run,
)

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "sample-github" / "payloads.json"

FETCHED_AT = "2026-12-12T21:52:00Z"


def _load_payloads() -> dict[str, dict[str, object]]:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_repository_fixture_round_trips() -> None:
    observation = normalize_repository(_load_payloads()["repository"], fetched_at=FETCHED_AT)
    assert observation.full_name == "Daunt02/muse-intelligence-toolkit"
    assert observation.default_branch == "main"
    assert observation.is_private is False
    assert observation.html_url == "https://github.com/Daunt02/muse-intelligence-toolkit"
    assert observation.provenance.source == "github-rest"
    assert observation.provenance.fetched_at == FETCHED_AT
    assert len(observation.provenance.payload_sha256) == 64


def test_commit_fixture_round_trips() -> None:
    observation = normalize_commit(_load_payloads()["commit"], fetched_at=FETCHED_AT)
    assert observation.sha == "7dec2771a8f1606075559b6b444c8415b6ec52c5"
    assert observation.message == "test(research): add evidence integration round-trip"
    assert observation.author_login == "Daunt02"
    assert observation.committed_at == "2026-12-08T06:14:12Z"
    assert observation.parent_count == 1


def test_unlinked_author_fixture_has_none_login() -> None:
    observation = normalize_commit(
        _load_payloads()["commit-unlinked-author"], fetched_at=FETCHED_AT
    )
    assert observation.author_login is None
    assert observation.parent_count == 1


def test_divergent_dates_fixture_uses_committer_date() -> None:
    observation = normalize_commit(
        _load_payloads()["commit-divergent-dates"], fetched_at=FETCHED_AT
    )
    assert observation.committed_at == "2026-12-05T12:30:00Z"
    assert observation.parent_count == 2


def test_run_success_fixture_round_trips() -> None:
    observation = normalize_workflow_run(_load_payloads()["run-success"], fetched_at=FETCHED_AT)
    assert observation.run_id == 48000568508
    assert observation.head_sha == "7dec2771a8f1606075559b6b444c8415b6ec52c5"
    assert observation.event == "push"
    assert observation.status == "completed"
    assert observation.conclusion == "success"
    assert observation.created_at == "2026-12-08T06:14:20Z"


def test_run_in_progress_fixture_has_none_conclusion() -> None:
    observation = normalize_workflow_run(_load_payloads()["run-in-progress"], fetched_at=FETCHED_AT)
    assert observation.status == "in_progress"
    assert observation.conclusion is None


def test_provenance_hash_is_stable_across_normalizations() -> None:
    payloads = _load_payloads()
    first = normalize_commit(payloads["commit"], fetched_at=FETCHED_AT)
    second = normalize_commit(payloads["commit"], fetched_at=FETCHED_AT)
    assert first == second
    assert first.provenance.payload_sha256 == second.provenance.payload_sha256


def test_run_missing_head_sha_fixture_raises() -> None:
    with pytest.raises(ValueError, match="head_sha"):
        normalize_workflow_run(_load_payloads()["run-missing-head-sha"], fetched_at=FETCHED_AT)


def test_repository_private_wrong_type_fixture_raises() -> None:
    with pytest.raises(ValueError, match="private"):
        normalize_repository(
            _load_payloads()["repository-private-wrong-type"], fetched_at=FETCHED_AT
        )

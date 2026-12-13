"""Unit tests for GitHub observation normalization (G1)."""

import hashlib
import json
from dataclasses import FrozenInstanceError

import pytest

from muse_intelligence.github import (
    CommitObservation,
    Provenance,
    RepositoryObservation,
    WorkflowRunObservation,
    normalize_commit,
    normalize_repository,
    normalize_workflow_run,
)

FETCHED_AT = "2026-12-12T21:52:00Z"


def _repo_payload() -> dict[str, object]:
    return {
        "full_name": "Daunt02/muse-intelligence-toolkit",
        "default_branch": "main",
        "private": False,
        "html_url": "https://github.com/Daunt02/muse-intelligence-toolkit",
    }


def _commit_payload() -> dict[str, object]:
    return {
        "sha": "7dec2771a8f1606075559b6b444c8415b6ec52c5",
        "commit": {
            "message": "test(research): add evidence integration round-trip",
            "author": {
                "name": "Benjamin Clark",
                "email": "author@example.invalid",
                "date": "2026-12-08T06:14:12Z",
            },
            "committer": {
                "name": "Benjamin Clark",
                "email": "author@example.invalid",
                "date": "2026-12-08T06:14:12Z",
            },
        },
        "author": {"login": "Daunt02"},
        "parents": [{"sha": "4f6efbff97d07d5075c60c4e06f41542b7bac4fc"}],
    }


def _run_payload() -> dict[str, object]:
    return {
        "id": 48000568508,
        "head_sha": "7dec2771a8f1606075559b6b444c8415b6ec52c5",
        "event": "push",
        "status": "completed",
        "conclusion": "success",
        "created_at": "2026-12-08T06:14:20Z",
        "html_url": "https://github.com/Daunt02/muse-intelligence-toolkit/actions/runs/48000568508",
    }


def _expected_hash(payload: dict[str, object]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def test_repository_happy_path() -> None:
    payload = _repo_payload()
    assert normalize_repository(payload, fetched_at=FETCHED_AT) == RepositoryObservation(
        full_name="Daunt02/muse-intelligence-toolkit",
        default_branch="main",
        is_private=False,
        html_url="https://github.com/Daunt02/muse-intelligence-toolkit",
        provenance=Provenance(
            source="github-rest",
            fetched_at=FETCHED_AT,
            payload_sha256=_expected_hash(payload),
        ),
    )


def test_commit_happy_path() -> None:
    payload = _commit_payload()
    assert normalize_commit(payload, fetched_at=FETCHED_AT) == CommitObservation(
        sha="7dec2771a8f1606075559b6b444c8415b6ec52c5",
        message="test(research): add evidence integration round-trip",
        author_login="Daunt02",
        committed_at="2026-12-08T06:14:12Z",
        parent_count=1,
        provenance=Provenance(
            source="github-rest",
            fetched_at=FETCHED_AT,
            payload_sha256=_expected_hash(payload),
        ),
    )


def test_workflow_run_happy_path() -> None:
    payload = _run_payload()
    assert normalize_workflow_run(payload, fetched_at=FETCHED_AT) == WorkflowRunObservation(
        run_id=48000568508,
        head_sha="7dec2771a8f1606075559b6b444c8415b6ec52c5",
        event="push",
        status="completed",
        conclusion="success",
        created_at="2026-12-08T06:14:20Z",
        html_url="https://github.com/Daunt02/muse-intelligence-toolkit/actions/runs/48000568508",
        provenance=Provenance(
            source="github-rest",
            fetched_at=FETCHED_AT,
            payload_sha256=_expected_hash(payload),
        ),
    )


def test_commit_author_null_is_none() -> None:
    payload = _commit_payload()
    payload["author"] = None
    assert normalize_commit(payload, fetched_at=FETCHED_AT).author_login is None


def test_commit_author_absent_is_none() -> None:
    payload = _commit_payload()
    del payload["author"]
    assert normalize_commit(payload, fetched_at=FETCHED_AT).author_login is None


def test_commit_author_login_missing_raises() -> None:
    payload = _commit_payload()
    payload["author"] = {"id": 1}
    with pytest.raises(ValueError, match=r"author\.login"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_commit_author_login_empty_raises() -> None:
    payload = _commit_payload()
    payload["author"] = {"login": "  "}
    with pytest.raises(ValueError, match=r"author\.login"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_commit_author_login_wrong_type_raises() -> None:
    payload = _commit_payload()
    payload["author"] = {"login": 42}
    with pytest.raises(ValueError, match=r"author\.login"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_commit_author_not_a_mapping_raises() -> None:
    payload = _commit_payload()
    payload["author"] = "Daunt02"
    with pytest.raises(ValueError, match="author"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_commit_committer_date_wins_over_author_date() -> None:
    payload = _commit_payload()
    commit = payload["commit"]
    assert isinstance(commit, dict)
    author = commit["author"]
    committer = commit["committer"]
    assert isinstance(author, dict)
    assert isinstance(committer, dict)
    author["date"] = "2026-12-01T10:00:00Z"
    committer["date"] = "2026-12-05T12:30:00Z"
    observation = normalize_commit(payload, fetched_at=FETCHED_AT)
    assert observation.committed_at == "2026-12-05T12:30:00Z"


def test_repository_private_int_raises() -> None:
    payload = _repo_payload()
    payload["private"] = 1
    with pytest.raises(ValueError, match="private"):
        normalize_repository(payload, fetched_at=FETCHED_AT)


def test_repository_private_string_raises() -> None:
    payload = _repo_payload()
    payload["private"] = "yes"
    with pytest.raises(ValueError, match="private"):
        normalize_repository(payload, fetched_at=FETCHED_AT)


def test_run_id_bool_raises() -> None:
    payload = _run_payload()
    payload["id"] = True
    with pytest.raises(ValueError, match="id"):
        normalize_workflow_run(payload, fetched_at=FETCHED_AT)


def test_run_id_string_raises() -> None:
    payload = _run_payload()
    payload["id"] = "48000568508"
    with pytest.raises(ValueError, match="id"):
        normalize_workflow_run(payload, fetched_at=FETCHED_AT)


def test_parents_absent_raises() -> None:
    payload = _commit_payload()
    del payload["parents"]
    with pytest.raises(ValueError, match="parents"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_parents_empty_is_zero() -> None:
    payload = _commit_payload()
    payload["parents"] = []
    assert normalize_commit(payload, fetched_at=FETCHED_AT).parent_count == 0


def test_parents_not_a_list_raises() -> None:
    payload = _commit_payload()
    payload["parents"] = 1
    with pytest.raises(ValueError, match="parents"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_missing_required_field_is_named() -> None:
    payload = _repo_payload()
    del payload["full_name"]
    with pytest.raises(ValueError, match="full_name"):
        normalize_repository(payload, fetched_at=FETCHED_AT)


def test_wrong_type_string_field_raises() -> None:
    payload = _repo_payload()
    payload["full_name"] = 123
    with pytest.raises(ValueError, match="full_name"):
        normalize_repository(payload, fetched_at=FETCHED_AT)


def test_unparseable_committer_date_raises() -> None:
    payload = _commit_payload()
    commit = payload["commit"]
    assert isinstance(commit, dict)
    committer = commit["committer"]
    assert isinstance(committer, dict)
    committer["date"] = "not-a-date"
    with pytest.raises(ValueError, match=r"commit\.committer\.date"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_unparseable_created_at_raises() -> None:
    payload = _run_payload()
    payload["created_at"] = "yesterday-ish"
    with pytest.raises(ValueError, match="created_at"):
        normalize_workflow_run(payload, fetched_at=FETCHED_AT)


def test_unparseable_fetched_at_raises() -> None:
    with pytest.raises(ValueError, match="fetched_at"):
        normalize_repository(_repo_payload(), fetched_at="not-a-timestamp")


def test_conclusion_null_is_none() -> None:
    payload = _run_payload()
    payload["status"] = "in_progress"
    payload["conclusion"] = None
    assert normalize_workflow_run(payload, fetched_at=FETCHED_AT).conclusion is None


def test_conclusion_absent_is_none() -> None:
    payload = _run_payload()
    del payload["conclusion"]
    assert normalize_workflow_run(payload, fetched_at=FETCHED_AT).conclusion is None


def test_conclusion_wrong_type_raises() -> None:
    payload = _run_payload()
    payload["conclusion"] = 7
    with pytest.raises(ValueError, match="conclusion"):
        normalize_workflow_run(payload, fetched_at=FETCHED_AT)


def test_hash_ignores_key_order() -> None:
    payload = _repo_payload()
    permuted = dict(reversed(list(payload.items())))
    first = normalize_repository(payload, fetched_at=FETCHED_AT)
    second = normalize_repository(permuted, fetched_at=FETCHED_AT)
    assert first.provenance.payload_sha256 == second.provenance.payload_sha256


def test_hash_changes_with_one_field_change() -> None:
    payload = _repo_payload()
    changed = _repo_payload()
    changed["default_branch"] = "develop"
    first = normalize_repository(payload, fetched_at=FETCHED_AT)
    second = normalize_repository(changed, fetched_at=FETCHED_AT)
    assert first.provenance.payload_sha256 != second.provenance.payload_sha256


def test_hash_stable_for_unicode_content() -> None:
    payload = _commit_payload()
    commit = payload["commit"]
    assert isinstance(commit, dict)
    commit["message"] = "docs: café notes ☕"
    first = normalize_commit(payload, fetched_at=FETCHED_AT)
    second = normalize_commit(payload, fetched_at=FETCHED_AT)
    assert first == second
    assert first.provenance.payload_sha256 == _expected_hash(payload)


def test_message_trailing_newline_is_stripped() -> None:
    payload = _commit_payload()
    commit = payload["commit"]
    assert isinstance(commit, dict)
    commit["message"] = "feat: something\n"
    assert normalize_commit(payload, fetched_at=FETCHED_AT).message == "feat: something"


def test_string_fields_are_stripped() -> None:
    payload = _repo_payload()
    payload["full_name"] = "  Daunt02/muse-intelligence-toolkit\n"
    observation = normalize_repository(payload, fetched_at=FETCHED_AT)
    assert observation.full_name == "Daunt02/muse-intelligence-toolkit"


def test_empty_string_field_raises() -> None:
    payload = _repo_payload()
    payload["default_branch"] = "   "
    with pytest.raises(ValueError, match="default_branch"):
        normalize_repository(payload, fetched_at=FETCHED_AT)


def test_observations_are_frozen() -> None:
    observation = normalize_repository(_repo_payload(), fetched_at=FETCHED_AT)
    with pytest.raises(FrozenInstanceError):
        observation.full_name = "other/repo"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        observation.provenance.source = "other"  # type: ignore[misc]


def test_extra_fields_are_ignored_but_hashed() -> None:
    payload = _repo_payload()
    enriched = _repo_payload()
    enriched["stargazers_count"] = 3
    first = normalize_repository(payload, fetched_at=FETCHED_AT)
    second = normalize_repository(enriched, fetched_at=FETCHED_AT)
    assert first.full_name == second.full_name
    assert first.provenance.payload_sha256 != second.provenance.payload_sha256


def test_commit_missing_committer_raises() -> None:
    payload = _commit_payload()
    commit = payload["commit"]
    assert isinstance(commit, dict)
    del commit["committer"]
    with pytest.raises(ValueError, match=r"commit\.committer"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_commit_not_a_mapping_raises() -> None:
    payload = _commit_payload()
    payload["commit"] = "not-a-mapping"
    with pytest.raises(ValueError, match="commit"):
        normalize_commit(payload, fetched_at=FETCHED_AT)


def test_sha_empty_raises_and_non_hex_is_accepted() -> None:
    payload = _commit_payload()
    payload["sha"] = "  "
    with pytest.raises(ValueError, match="sha"):
        normalize_commit(payload, fetched_at=FETCHED_AT)
    payload["sha"] = "not-a-hex-sha"
    assert normalize_commit(payload, fetched_at=FETCHED_AT).sha == "not-a-hex-sha"


def test_same_payload_same_observation() -> None:
    first = normalize_commit(_commit_payload(), fetched_at=FETCHED_AT)
    second = normalize_commit(_commit_payload(), fetched_at=FETCHED_AT)
    assert first == second

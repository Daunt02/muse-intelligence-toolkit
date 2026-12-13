"""GitHub observation contracts and normalization.

Pure, standard-library-only helpers: normalize caller-supplied GitHub
REST payloads into typed, provenance-carrying observations. This module
performs no I/O and no network access, and never sees a credential;
inputs are treated as untrusted data. An observation never grants
authorization, never triggers execution, and never changes
authorization state.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

__all__ = [
    "CommitObservation",
    "Provenance",
    "RepositoryObservation",
    "WorkflowRunObservation",
    "normalize_commit",
    "normalize_repository",
    "normalize_workflow_run",
]


@dataclass(frozen=True)
class Provenance:
    """Where an observation came from and the payload it came from."""

    source: str
    fetched_at: str
    payload_sha256: str


@dataclass(frozen=True)
class RepositoryObservation:
    """One normalized GitHub repository observation with provenance."""

    full_name: str
    default_branch: str
    is_private: bool
    html_url: str
    provenance: Provenance


@dataclass(frozen=True)
class CommitObservation:
    """One normalized GitHub commit observation with provenance.

    ``author_login`` is None when the commit email resolves to no
    GitHub account: unlinked authorship is an observation, not a
    failure. ``committed_at`` is the committer date, not the author
    date.
    """

    sha: str
    message: str
    author_login: str | None
    committed_at: str
    parent_count: int
    provenance: Provenance


@dataclass(frozen=True)
class WorkflowRunObservation:
    """One normalized GitHub workflow-run observation with provenance.

    ``conclusion`` is None for queued or in-progress runs; it is never
    synthesized into a verdict.
    """

    run_id: int
    head_sha: str
    event: str
    status: str
    conclusion: str | None
    created_at: str
    html_url: str
    provenance: Provenance


def _required(mapping: Mapping[str, object], key: str, field: str) -> object:
    if key not in mapping:
        raise ValueError(f"{field}: missing required field")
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


def _require_bool(value: object, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field}: expected a boolean")
    return value


def _require_int(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field}: expected an integer")
    return value


def _validate_iso8601(value: str, field: str) -> None:
    try:
        datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field}: not an ISO-8601 timestamp") from None


def _require_timestamp(value: object, field: str) -> str:
    timestamp = _require_str(value, field)
    _validate_iso8601(timestamp, field)
    return timestamp


def _payload_sha256(payload: Mapping[str, object]) -> str:
    try:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        raise ValueError("payload: not JSON-serializable") from None
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _provenance(payload: Mapping[str, object], fetched_at: str) -> Provenance:
    return Provenance(
        source="github-rest",
        fetched_at=_require_timestamp(fetched_at, "fetched_at"),
        payload_sha256=_payload_sha256(payload),
    )


def _author_login(payload: Mapping[str, object]) -> str | None:
    if "author" not in payload or payload["author"] is None:
        return None
    author = _require_mapping(payload["author"], "author")
    return _require_str(_required(author, "login", "author.login"), "author.login")


def _parent_count(payload: Mapping[str, object]) -> int:
    parents = _required(payload, "parents", "parents")
    if not isinstance(parents, list):
        raise ValueError("parents: expected a list")
    return len(parents)


def _conclusion(payload: Mapping[str, object]) -> str | None:
    value = payload.get("conclusion")
    if value is None:
        return None
    return _require_str(value, "conclusion")


def normalize_repository(
    payload: Mapping[str, object], *, fetched_at: str
) -> RepositoryObservation:
    """Normalize one caller-supplied GitHub repository payload.

    Pure function: no I/O, no network access, no credentials. Raises
    ValueError naming the offending field for missing fields, wrong
    types, empty strings, and non-ISO-8601 timestamps. Extra payload
    fields are ignored; the payload hash in provenance makes the
    selection auditable.
    """
    return RepositoryObservation(
        full_name=_require_str(_required(payload, "full_name", "full_name"), "full_name"),
        default_branch=_require_str(
            _required(payload, "default_branch", "default_branch"), "default_branch"
        ),
        is_private=_require_bool(_required(payload, "private", "private"), "private"),
        html_url=_require_str(_required(payload, "html_url", "html_url"), "html_url"),
        provenance=_provenance(payload, fetched_at),
    )


def normalize_commit(payload: Mapping[str, object], *, fetched_at: str) -> CommitObservation:
    """Normalize one caller-supplied GitHub commit payload.

    Pure function: no I/O, no network access, no credentials. Raises
    ValueError naming the offending field for missing fields, wrong
    types, empty strings, and non-ISO-8601 timestamps. ``author_login``
    is None when the top-level author is null or absent; a present but
    broken author raises. ``committed_at`` reads the committer date.
    """
    commit = _require_mapping(_required(payload, "commit", "commit"), "commit")
    committer = _require_mapping(
        _required(commit, "committer", "commit.committer"), "commit.committer"
    )
    return CommitObservation(
        sha=_require_str(_required(payload, "sha", "sha"), "sha"),
        message=_require_str(_required(commit, "message", "commit.message"), "commit.message"),
        author_login=_author_login(payload),
        committed_at=_require_timestamp(
            _required(committer, "date", "commit.committer.date"), "commit.committer.date"
        ),
        parent_count=_parent_count(payload),
        provenance=_provenance(payload, fetched_at),
    )


def normalize_workflow_run(
    payload: Mapping[str, object], *, fetched_at: str
) -> WorkflowRunObservation:
    """Normalize one caller-supplied GitHub workflow-run payload.

    Pure function: no I/O, no network access, no credentials. Raises
    ValueError naming the offending field for missing fields, wrong
    types, empty strings, and non-ISO-8601 timestamps. ``conclusion``
    is None when null or absent; a present non-string raises.
    """
    return WorkflowRunObservation(
        run_id=_require_int(_required(payload, "id", "id"), "id"),
        head_sha=_require_str(_required(payload, "head_sha", "head_sha"), "head_sha"),
        event=_require_str(_required(payload, "event", "event"), "event"),
        status=_require_str(_required(payload, "status", "status"), "status"),
        conclusion=_conclusion(payload),
        created_at=_require_timestamp(_required(payload, "created_at", "created_at"), "created_at"),
        html_url=_require_str(_required(payload, "html_url", "html_url"), "html_url"),
        provenance=_provenance(payload, fetched_at),
    )

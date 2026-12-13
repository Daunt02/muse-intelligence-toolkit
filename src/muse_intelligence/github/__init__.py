"""GitHub observation capability namespace.

Slice G1 adds typed GitHub REST observation contracts and pure
payload normalization; a fetching client remains pending a threat
model, explicit review, and separate authorization.
"""

from .observations import (
    CommitObservation,
    Provenance,
    RepositoryObservation,
    WorkflowRunObservation,
    normalize_commit,
    normalize_repository,
    normalize_workflow_run,
)

__all__ = [
    "CommitObservation",
    "Provenance",
    "RepositoryObservation",
    "WorkflowRunObservation",
    "normalize_commit",
    "normalize_repository",
    "normalize_workflow_run",
]

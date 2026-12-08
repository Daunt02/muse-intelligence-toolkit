"""Research evidence capability namespace.

Slice R1 adds typed evidence contracts and pure normalization; source
adapters that fetch, persistence, and ranking remain pending
authorization.
"""

from .evidence import (
    CaptureMetadata,
    Citation,
    Evidence,
    Source,
    normalize_evidence,
)

__all__ = [
    "CaptureMetadata",
    "Citation",
    "Evidence",
    "Source",
    "normalize_evidence",
]

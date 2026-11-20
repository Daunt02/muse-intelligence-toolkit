"""Repository intelligence capability namespace.

Slice S2 adds the deterministic local inventory; other repository
capabilities remain pending authorization.
"""

from .inventory import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_MAX_ENTRIES,
    FileEntry,
    InventoryResult,
    Provenance,
    inventory,
    language_for_path,
)

__all__ = [
    "DEFAULT_MAX_DEPTH",
    "DEFAULT_MAX_ENTRIES",
    "FileEntry",
    "InventoryResult",
    "Provenance",
    "inventory",
    "language_for_path",
]

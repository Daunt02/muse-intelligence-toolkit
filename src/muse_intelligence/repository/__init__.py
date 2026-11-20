"""Repository intelligence capability namespace.

Slices S2–S3 add the deterministic local inventory and the AST import
graph; other repository capabilities remain pending authorization.
"""

from .graph import (
    ImportGraph,
    ModuleNode,
    UnparsableFile,
    build_import_graph,
    module_name_for_path,
)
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
    "ImportGraph",
    "InventoryResult",
    "ModuleNode",
    "Provenance",
    "UnparsableFile",
    "build_import_graph",
    "inventory",
    "language_for_path",
    "module_name_for_path",
]

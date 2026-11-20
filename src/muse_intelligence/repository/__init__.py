"""Repository intelligence capability namespace.

Slices S2–S4 add the deterministic local inventory, the AST import
graph, and architecture drift reporting; other repository capabilities
remain pending authorization.
"""

from .drift import (
    DeclaredArchitecture,
    DriftFinding,
    DriftReport,
    declared_architecture_for_this_repo,
    report_drift,
)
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
    "DeclaredArchitecture",
    "DriftFinding",
    "DriftReport",
    "FileEntry",
    "ImportGraph",
    "InventoryResult",
    "ModuleNode",
    "Provenance",
    "UnparsableFile",
    "build_import_graph",
    "declared_architecture_for_this_repo",
    "inventory",
    "language_for_path",
    "module_name_for_path",
    "report_drift",
]

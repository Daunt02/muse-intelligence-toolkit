"""Standard-library AST import graph.

MIT-001 Slice S3. Standard library only, read-only: enumerates ``.py``
files with the S2 inventory, parses each file's text with ``ast`` and
reports the import graph. It never imports, executes, or evaluates
target code, never writes to the scanned tree, and never touches the
network. Graph construction only — no drift judgement, no cycle
reporting, no architecture verdicts (that is S4).

File bytes are decoded the way CPython does (``tokenize.detect_encoding``:
UTF-8 BOM and PEP 263 coding cookies), so valid Python in legacy
encodings parses instead of being misclassified as unparsable
(F-S5-3 repair). Two different ``.py`` paths mapping to the same dotted
module name raise ``ValueError`` instead of emitting an ambiguous graph
(F-S5-2 repair).
"""

from __future__ import annotations

import ast
import io
import tokenize
from dataclasses import dataclass
from pathlib import Path

from .inventory import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_MAX_ENTRIES,
    TOOL_NAME,
    TOOL_VERSION,
    InventoryResult,
    Provenance,
    inventory,
)

__all__ = [
    "ImportGraph",
    "ModuleNode",
    "UnparsableFile",
    "build_import_graph",
    "module_name_for_path",
]


@dataclass(frozen=True)
class ModuleNode:
    """One module: its dotted name, resolved imports, unresolved imports."""

    name: str
    imports: tuple[str, ...] = ()
    unresolved: tuple[str, ...] = ()


@dataclass(frozen=True)
class UnparsableFile:
    """A ``.py`` file that could not be read or parsed; the run continues."""

    relative_path: str
    error: str


@dataclass(frozen=True)
class ImportGraph:
    """Complete result of one import-graph build."""

    root: str
    modules: tuple[ModuleNode, ...] = ()
    edges: tuple[tuple[str, str], ...] = ()
    unparsable: tuple[UnparsableFile, ...] = ()
    provenance: Provenance | None = None


def module_name_for_path(relative_path: str, root_name: str) -> str:
    """Return the dotted module name for a ``.py`` file's relative path.

    ``pkg/a.py`` -> ``pkg.a``; ``pkg/__init__.py`` -> ``pkg``. A
    top-level ``__init__.py`` names the root package, so it takes the
    scanned root directory's name.
    """
    parts = Path(relative_path).with_suffix("").parts
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    if not parts:
        return root_name
    return ".".join(parts)


def _containing_package(module_name: str, is_package: bool) -> str:
    """Return the dotted package a module's relative imports resolve in."""
    if is_package:
        return module_name
    if "." in module_name:
        return module_name.rsplit(".", 1)[0]
    return ""


def _resolve_relative(package: str, level: int, module: str | None, alias: str) -> str | None:
    """Resolve one relative import to a dotted name, or None if not possible.

    ``level`` is the number of leading dots. The import resolves inside
    the scanned tree only when the containing package is deep enough;
    otherwise it is unresolvable and the caller records it as written.
    """
    parts = package.split(".") if package else []
    if len(parts) < level:
        return None
    base = parts[: len(parts) - (level - 1)] if level > 1 else parts
    resolved = ".".join(base)
    if not resolved:
        return None
    if module is not None:
        return f"{resolved}.{module}"
    if alias == "*":
        # A relative star import imports the package / resolved module
        # itself (``from . import *`` -> the containing package), not a
        # phantom ``pkg.*`` module (F-S5-1 repair).
        return resolved
    return f"{resolved}.{alias}"


def _as_written(level: int, module: str | None, alias: str) -> str:
    """Render an unresolvable relative import exactly as written."""
    dots = "." * level
    if module is not None:
        return f"{dots}{module}"
    return f"{dots}{alias}"


def _collect_imports(
    tree: ast.Module, module_name: str, is_package: bool
) -> tuple[set[str], set[str]]:
    """Collect resolved and unresolved imports from one parsed module."""
    package = _containing_package(module_name, is_package)
    imports: set[str] = set()
    unresolved: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module is not None:
                    imports.add(node.module)
            else:
                for alias in node.names:
                    resolved = _resolve_relative(package, node.level, node.module, alias.name)
                    if resolved is None:
                        unresolved.add(_as_written(node.level, node.module, alias.name))
                    else:
                        imports.add(resolved)
    return imports, unresolved


def build_import_graph(
    root: str | Path,
    *,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> ImportGraph:
    """Build the import graph of the ``.py`` files under ``root``.

    Enumeration goes through the S2 ``inventory()`` so root containment,
    symlink handling, skipped directories, and depth/entry limits are
    identical. Each file's bytes are decoded the way CPython does
    (``tokenize.detect_encoding``) and parsed with ``ast.parse``;
    target code is never imported or executed. Files that cannot be
    decoded or parsed are recorded in ``unparsable`` and do not fail
    the run. Two different paths mapping to the same dotted module name
    raise ``ValueError`` instead of emitting an ambiguous graph.
    Results are sorted deterministically throughout.
    """
    scanned: InventoryResult = inventory(root, max_depth=max_depth, max_entries=max_entries)
    resolved_root = Path(scanned.root)
    root_name = resolved_root.name

    modules: list[ModuleNode] = []
    unparsable: list[UnparsableFile] = []
    seen_names: dict[str, str] = {}
    for entry in scanned.entries:
        if entry.language != "Python":
            continue
        rel = entry.relative_path
        is_package = Path(rel).name == "__init__.py"
        module_name = module_name_for_path(rel, root_name)
        if module_name in seen_names:
            raise ValueError(
                f"duplicate module name {module_name!r}: "
                f"{seen_names[module_name]!r} and {rel!r} map to the same module"
            )
        seen_names[module_name] = rel
        try:
            raw = (resolved_root / rel).read_bytes()
        except OSError as exc:
            unparsable.append(UnparsableFile(rel, str(exc)))
            continue
        try:
            encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
            source = raw.decode(encoding)
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            unparsable.append(UnparsableFile(rel, str(exc)))
            continue
        try:
            tree = ast.parse(source, filename=rel)
        except SyntaxError as exc:
            unparsable.append(UnparsableFile(rel, str(exc)))
            continue
        imports, unresolved = _collect_imports(tree, module_name, is_package)
        modules.append(
            ModuleNode(
                name=module_name,
                imports=tuple(sorted(imports)),
                unresolved=tuple(sorted(unresolved)),
            )
        )

    modules.sort(key=lambda m: m.name)
    edges = sorted({(m.name, imported) for m in modules for imported in m.imports})
    unparsable.sort(key=lambda u: u.relative_path)

    return ImportGraph(
        root=scanned.root,
        modules=tuple(modules),
        edges=tuple(edges),
        unparsable=tuple(unparsable),
        provenance=Provenance(TOOL_NAME, TOOL_VERSION, scanned.root),
    )

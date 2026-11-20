"""Deterministic local repository inventory.

MIT-001 Slice S2. Standard library only, read-only: walks a local
directory tree and reports file paths, sizes, and languages. It never
reads file contents, never follows symlinks, never writes to the
scanned tree, and never touches the network.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "DEFAULT_MAX_DEPTH",
    "DEFAULT_MAX_ENTRIES",
    "FileEntry",
    "InventoryResult",
    "Provenance",
    "inventory",
    "language_for_path",
]

TOOL_NAME = "muse-intelligence-toolkit"
TOOL_VERSION = "0.1.0"

DEFAULT_MAX_DEPTH = 12
DEFAULT_MAX_ENTRIES = 100000

_SKIP_DIRS = frozenset({".git", "__pycache__"})

_LANGUAGE_BY_EXTENSION = {
    ".py": "Python",
    ".md": "Markdown",
    ".toml": "TOML",
    ".json": "JSON",
    ".txt": "Text",
    ".yml": "YAML",
    ".yaml": "YAML",
}


@dataclass(frozen=True)
class FileEntry:
    """One inventoried file: POSIX relative path, size, language."""

    relative_path: str
    size_bytes: int
    language: str


@dataclass(frozen=True)
class Provenance:
    """Where an inventory result came from."""

    tool: str
    version: str
    scanned_root: str


@dataclass(frozen=True)
class InventoryResult:
    """Complete result of one inventory scan."""

    root: str
    entries: tuple[FileEntry, ...] = ()
    file_count: int = 0
    total_bytes: int = 0
    language_counts: dict[str, int] = field(default_factory=dict)
    skipped_symlinks: tuple[str, ...] = ()
    skipped_non_regular: tuple[str, ...] = ()
    provenance: Provenance | None = None


def language_for_path(path: str | Path) -> str:
    """Return the language label for a path's extension, else "Unknown"."""
    suffix = Path(path).suffix.lower()
    return _LANGUAGE_BY_EXTENSION.get(suffix, "Unknown")


def inventory(
    root: str | Path,
    *,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> InventoryResult:
    """Inventory the directory tree at ``root``.

    Entries are sorted deterministically by POSIX relative path, so the
    same tree always yields the same result. Symlinked entries are
    recorded in ``skipped_symlinks`` and never traversed. Entries that
    are neither directories, regular files, nor symlinks (FIFOs,
    sockets, devices) are recorded in ``skipped_non_regular`` and
    otherwise ignored, so no scanned entry vanishes silently.
    ``.git`` and ``__pycache__`` directories are skipped. ``max_depth``
    limits how deep directories may nest below the root (root is depth
    0); a deeper directory raises ``ValueError``. ``max_entries`` caps
    the number of inventoried files; exceeding it raises ``ValueError``.
    A file that disappears between listing and stat raises
    ``ValueError`` rather than leaking a raw ``OSError``.
    """
    if max_depth < 1:
        raise ValueError(f"max_depth must be at least 1, got {max_depth}")
    if max_entries < 0:
        raise ValueError(f"max_entries must not be negative, got {max_entries}")

    resolved = Path(root).resolve()
    if not resolved.exists():
        raise ValueError(f"inventory root does not exist: {root}")
    if not resolved.is_dir():
        raise ValueError(f"inventory root is not a directory: {root}")

    entries: list[FileEntry] = []
    skipped: list[str] = []
    skipped_non_regular: list[str] = []
    stack: list[tuple[Path, int]] = [(resolved, 0)]
    while stack:
        current, depth = stack.pop()
        try:
            children = sorted(os.scandir(current), key=lambda e: e.name)
        except OSError as exc:
            raise ValueError(f"cannot list directory: {current}: {exc}") from exc
        subdirs: list[Path] = []
        for child in children:
            rel = Path(child.path).relative_to(resolved).as_posix()
            if child.is_symlink():
                skipped.append(rel)
                continue
            if child.is_dir(follow_symlinks=False):
                if child.name in _SKIP_DIRS:
                    continue
                if depth + 1 > max_depth:
                    raise ValueError(f"directory depth exceeds max_depth={max_depth}: {rel}")
                subdirs.append(Path(child.path))
            elif child.is_file(follow_symlinks=False):
                if len(entries) >= max_entries:
                    raise ValueError(f"entry count exceeds max_entries={max_entries}")
                try:
                    size = child.stat(follow_symlinks=False).st_size
                except OSError as exc:
                    raise ValueError(f"cannot stat entry: {rel}: {exc}") from exc
                entries.append(FileEntry(rel, size, language_for_path(child.name)))
            else:
                skipped_non_regular.append(rel)
        for subdir in reversed(subdirs):
            stack.append((subdir, depth + 1))

    entries.sort(key=lambda e: e.relative_path)
    skipped.sort()
    skipped_non_regular.sort()
    language_counts: dict[str, int] = {}
    total_bytes = 0
    for entry in entries:
        language_counts[entry.language] = language_counts.get(entry.language, 0) + 1
        total_bytes += entry.size_bytes

    return InventoryResult(
        root=str(resolved),
        entries=tuple(entries),
        file_count=len(entries),
        total_bytes=total_bytes,
        language_counts=dict(sorted(language_counts.items())),
        skipped_symlinks=tuple(skipped),
        skipped_non_regular=tuple(skipped_non_regular),
        provenance=Provenance(TOOL_NAME, TOOL_VERSION, str(resolved)),
    )

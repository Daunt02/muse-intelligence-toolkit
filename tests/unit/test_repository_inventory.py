"""Unit tests for the deterministic local repository inventory (S2)."""

import os
from pathlib import Path

import pytest

from muse_intelligence.repository import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_MAX_ENTRIES,
    FileEntry,
    InventoryResult,
    inventory,
    language_for_path,
)


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _serialize(result: InventoryResult) -> str:
    lines = [
        f"{entry.relative_path}\t{entry.size_bytes}\t{entry.language}" for entry in result.entries
    ]
    lines.append(f"count={result.file_count}")
    lines.append(f"bytes={result.total_bytes}")
    lines.append(f"counts={result.language_counts}")
    lines.append(f"skipped={result.skipped_symlinks}")
    return "\n".join(lines)


def test_empty_dir(tmp_path: Path) -> None:
    result = inventory(tmp_path)
    assert result.file_count == 0
    assert result.total_bytes == 0
    assert result.entries == ()
    assert result.language_counts == {}
    assert result.skipped_symlinks == ()
    assert result.provenance is not None
    assert result.provenance.tool == "muse-intelligence-toolkit"
    assert result.provenance.version == "0.1.0"
    assert result.provenance.scanned_root == str(tmp_path.resolve())


def test_nested_deterministic_ordering(tmp_path: Path) -> None:
    # Created in reverse-sorted order on purpose; output must be sorted.
    _write(tmp_path / "zebra.py", "x = 1\n")
    _write(tmp_path / "apple.md", "# hi\n")
    _write(tmp_path / "sub" / "middle.toml", "a = 1\n")
    _write(tmp_path / "sub" / "aardvark.txt", "a\n")
    result = inventory(tmp_path)
    paths = [entry.relative_path for entry in result.entries]
    assert paths == sorted(paths)
    assert paths == [
        "apple.md",
        "sub/aardvark.txt",
        "sub/middle.toml",
        "zebra.py",
    ]
    assert result.file_count == 4


def test_language_counts(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "pass\n")
    _write(tmp_path / "b.py", "pass\n")
    _write(tmp_path / "c.md", "# c\n")
    _write(tmp_path / "d.toml", "x = 1\n")
    _write(tmp_path / "e.json", "{}\n")
    _write(tmp_path / "f.txt", "hi\n")
    _write(tmp_path / "g.yml", "k: v\n")
    _write(tmp_path / "h.yaml", "k: v\n")
    _write(tmp_path / "i.bin", "binary?")
    result = inventory(tmp_path)
    assert result.language_counts == {
        "JSON": 1,
        "Markdown": 1,
        "Python": 2,
        "TOML": 1,
        "Text": 1,
        "Unknown": 1,
        "YAML": 2,
    }
    assert language_for_path("x.PY") == "Python"
    assert language_for_path("x.zzz") == "Unknown"
    assert language_for_path(Path("x.md")) == "Markdown"


def test_symlink_not_followed(tmp_path: Path) -> None:
    real_file = _write(tmp_path / "real.py", "pass\n")
    real_dir = tmp_path / "real_dir"
    real_dir.mkdir()
    _write(real_dir / "inside.py", "pass\n")
    os.symlink(real_file, tmp_path / "link_file.py")
    os.symlink(real_dir, tmp_path / "link_dir", target_is_directory=True)
    result = inventory(tmp_path)
    paths = [entry.relative_path for entry in result.entries]
    assert paths == ["real.py", "real_dir/inside.py"]
    assert result.skipped_symlinks == ("link_dir", "link_file.py")
    assert result.file_count == 2


def test_missing_root_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="does not exist"):
        inventory(tmp_path / "no-such-dir")


def test_file_as_root_raises(tmp_path: Path) -> None:
    target = _write(tmp_path / "a.py", "pass\n")
    with pytest.raises(ValueError, match="not a directory"):
        inventory(target)


def test_depth_limit(tmp_path: Path) -> None:
    deep = tmp_path
    for name in ("a", "b", "c", "d"):
        deep = deep / name
        deep.mkdir()
    _write(deep / "leaf.py", "pass\n")
    with pytest.raises(ValueError, match="max_depth"):
        inventory(tmp_path, max_depth=2)
    # Within the limit the same tree inventories fine.
    result = inventory(tmp_path, max_depth=4)
    assert result.file_count == 1
    assert result.entries[0].relative_path == "a/b/c/d/leaf.py"


def test_git_and_pycache_skipped(tmp_path: Path) -> None:
    _write(tmp_path / ".git" / "config", "[core]\n")
    _write(tmp_path / "__pycache__" / "mod.pyc", "junk")
    _write(tmp_path / "keep.py", "pass\n")
    result = inventory(tmp_path)
    assert [entry.relative_path for entry in result.entries] == ["keep.py"]
    assert result.file_count == 1


def test_repeat_run_byte_identical(tmp_path: Path) -> None:
    _write(tmp_path / "b.py", "x = 2\n")
    _write(tmp_path / "a.md", "# a\n")
    _write(tmp_path / "sub" / "c.toml", "y = 3\n")
    first = inventory(tmp_path)
    second = inventory(tmp_path)
    assert _serialize(first) == _serialize(second)
    assert first == second


def test_max_entries_cap(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "pass\n")
    _write(tmp_path / "b.py", "pass\n")
    _write(tmp_path / "c.py", "pass\n")
    with pytest.raises(ValueError, match="max_entries"):
        inventory(tmp_path, max_entries=2)


def test_sample_repo_fixture() -> None:
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "sample-repo"
    result = inventory(fixture)
    paths = [entry.relative_path for entry in result.entries]
    assert paths == [
        "README.md",
        "data/empty.txt",
        "pyproject.toml",
        "src/sample/main.py",
    ]
    assert result.file_count == 4
    assert result.language_counts == {
        "Markdown": 1,
        "Python": 1,
        "TOML": 1,
        "Text": 1,
    }
    by_path = {entry.relative_path: entry for entry in result.entries}
    assert by_path["data/empty.txt"].size_bytes == 0
    assert by_path["data/empty.txt"].language == "Text"
    assert isinstance(by_path["src/sample/main.py"], FileEntry)


def test_defaults_are_documented_constants() -> None:
    assert DEFAULT_MAX_DEPTH == 12
    assert DEFAULT_MAX_ENTRIES == 100000


def test_non_regular_file_skipped(tmp_path: Path) -> None:
    # F-S5-5 repair: a FIFO is neither a directory, a regular file, nor
    # a symlink — it must be reported, not silently dropped.
    _write(tmp_path / "real.py", "pass\n")
    os.mkfifo(tmp_path / "pipe")
    result = inventory(tmp_path)
    assert [entry.relative_path for entry in result.entries] == ["real.py"]
    assert result.skipped_non_regular == ("pipe",)
    assert result.skipped_symlinks == ()
    assert result.file_count == 1

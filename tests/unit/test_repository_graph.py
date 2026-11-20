"""Unit tests for the standard-library AST import graph (S3)."""

from pathlib import Path

from muse_intelligence.repository import (
    build_import_graph,
    module_name_for_path,
)


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _by_name(graph):  # type: ignore[no-untyped-def]
    return {module.name: module for module in graph.modules}


def test_plain_imports(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "import os\nimport sys\nfrom collections import OrderedDict\n")
    _write(tmp_path / "b.py", "from os.path import join\n")
    graph = build_import_graph(tmp_path)
    modules = _by_name(graph)
    assert modules["a"].imports == ("collections", "os", "sys")
    assert modules["a"].unresolved == ()
    assert modules["b"].imports == ("os.path",)
    assert graph.edges == (
        ("a", "collections"),
        ("a", "os"),
        ("a", "sys"),
        ("b", "os.path"),
    )


def test_relative_import_resolution(tmp_path: Path) -> None:
    _write(tmp_path / "pkg" / "__init__.py", '"""Package."""\n')
    _write(tmp_path / "pkg" / "a.py", "from . import b\nfrom .c import thing\n")
    _write(tmp_path / "pkg" / "b.py", "from . import a\n")
    _write(tmp_path / "pkg" / "c.py", '"""No imports."""\n')
    graph = build_import_graph(tmp_path)
    modules = _by_name(graph)
    assert modules["pkg"].imports == ()
    assert modules["pkg.a"].imports == ("pkg.b", "pkg.c")
    assert modules["pkg.b"].imports == ("pkg.a",)
    assert modules["pkg.c"].imports == ()
    assert graph.edges == (
        ("pkg.a", "pkg.b"),
        ("pkg.a", "pkg.c"),
        ("pkg.b", "pkg.a"),
    )


def test_unresolvable_relative_import_recorded(tmp_path: Path) -> None:
    _write(tmp_path / "pkg" / "__init__.py", '"""Package."""\n')
    _write(tmp_path / "pkg" / "a.py", "from .. import escaped\nfrom ...sibling import x\n")
    graph = build_import_graph(tmp_path)
    modules = _by_name(graph)
    assert modules["pkg.a"].imports == ()
    assert modules["pkg.a"].unresolved == ("...sibling", "..escaped")
    assert graph.edges == ()


def test_syntax_error_recorded_and_run_continues(tmp_path: Path) -> None:
    _write(tmp_path / "broken.py", "def broken(:\n")
    _write(tmp_path / "good.py", "import os\n")
    graph = build_import_graph(tmp_path)
    assert [module.name for module in graph.modules] == ["good"]
    assert len(graph.unparsable) == 1
    assert graph.unparsable[0].relative_path == "broken.py"
    assert graph.unparsable[0].error != ""
    assert graph.edges == (("good", "os"),)


def test_empty_dir(tmp_path: Path) -> None:
    graph = build_import_graph(tmp_path)
    assert graph.modules == ()
    assert graph.edges == ()
    assert graph.unparsable == ()
    assert graph.provenance is not None
    assert graph.provenance.tool == "muse-intelligence-toolkit"
    assert graph.provenance.version == "0.1.0"
    assert graph.provenance.scanned_root == str(tmp_path.resolve())


def test_deterministic_repeat(tmp_path: Path) -> None:
    _write(tmp_path / "zebra.py", "import sys\n")
    _write(tmp_path / "apple.py", "import os\n")
    _write(tmp_path / "sub" / "middle.py", "from .. import zebra\n")
    first = build_import_graph(tmp_path)
    second = build_import_graph(tmp_path)
    assert first == second
    assert [module.name for module in first.modules] == [
        "apple",
        "sub.middle",
        "zebra",
    ]
    assert first.edges == (("apple", "os"), ("zebra", "sys"))
    assert _by_name(first)["sub.middle"].unresolved == ("..zebra",)


def test_target_code_is_never_executed(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "sample-graph"
    monkeypatch.chdir(tmp_path)
    graph = build_import_graph(fixture)
    assert not (tmp_path / "MARKER").exists()
    assert not (fixture / "MARKER").exists()
    modules = _by_name(graph)
    assert modules["side_effect"].imports == ("pathlib",)


def test_sample_repo_fixture() -> None:
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "sample-repo"
    graph = build_import_graph(fixture)
    assert [module.name for module in graph.modules] == ["src.sample.main"]
    assert graph.modules[0].imports == ()
    assert graph.edges == ()
    assert graph.unparsable == ()


def test_sample_graph_fixture() -> None:
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "sample-graph"
    graph = build_import_graph(fixture)
    modules = _by_name(graph)
    assert sorted(modules) == [
        "pkg",
        "pkg.a",
        "pkg.b",
        "pkg.c",
        "side_effect",
    ]
    assert "broken" not in modules
    assert modules["pkg"].imports == ()
    assert modules["pkg.a"].imports == ("os", "pkg.b", "pkg.c")
    assert modules["pkg.b"].imports == ("pkg.a",)
    assert modules["pkg.c"].imports == ()
    assert modules["side_effect"].imports == ("pathlib",)
    assert graph.edges == (
        ("pkg.a", "os"),
        ("pkg.a", "pkg.b"),
        ("pkg.a", "pkg.c"),
        ("pkg.b", "pkg.a"),
        ("side_effect", "pathlib"),
    )
    assert [u.relative_path for u in graph.unparsable] == ["broken.py"]


def test_module_name_for_path() -> None:
    assert module_name_for_path("pkg/a.py", "root") == "pkg.a"
    assert module_name_for_path("pkg/__init__.py", "root") == "pkg"
    assert module_name_for_path("main.py", "root") == "main"
    assert module_name_for_path("__init__.py", "myroot") == "myroot"

"""Unit tests for architecture drift reporting (S4)."""

from pathlib import Path

from muse_intelligence.repository import (
    DeclaredArchitecture,
    declared_architecture_for_this_repo,
    report_drift,
)


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _kinds(report):  # type: ignore[no-untyped-def]
    return [(f.kind, f.module, f.imported) for f in report.findings]


def test_undeclared_module_reported(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "import os\n")
    _write(tmp_path / "b.py", '"""No imports."""\n')
    declared = DeclaredArchitecture(modules=("a",), allowed_imports=None)
    report = report_drift(tmp_path, declared)
    assert _kinds(report) == [("UNDECLARED_MODULE", "b", None)]
    assert report.counts == {
        "UNDECLARED_MODULE": 1,
        "MISSING_MODULE": 0,
        "UNEXPECTED_IMPORT": 0,
        "UNPARSABLE_MODULE": 0,
    }
    assert report.import_rules_declared is False
    assert report.provenance is not None
    assert report.provenance.tool == "muse-intelligence-toolkit"
    assert report.provenance.version == "0.1.0"


def test_missing_module_reported(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "import os\n")
    declared = DeclaredArchitecture(modules=("a", "ghost"), allowed_imports=None)
    report = report_drift(tmp_path, declared)
    assert _kinds(report) == [("MISSING_MODULE", "ghost", None)]
    assert report.counts["MISSING_MODULE"] == 1


def test_unexpected_import_reported(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "import os\nimport sys\n")
    declared = DeclaredArchitecture(modules=("a",), allowed_imports=frozenset({("a", "os")}))
    report = report_drift(tmp_path, declared)
    assert _kinds(report) == [("UNEXPECTED_IMPORT", "a", "sys")]
    assert report.import_rules_declared is True
    assert report.counts["UNEXPECTED_IMPORT"] == 1


def test_zero_findings_when_graph_matches_declared(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "import os\n")
    _write(tmp_path / "b.py", "from a import x\n")
    declared = DeclaredArchitecture(
        modules=("a", "b"),
        allowed_imports=frozenset({("a", "os"), ("b", "a")}),
    )
    report = report_drift(tmp_path, declared)
    assert report.findings == ()
    assert report.counts == {
        "UNDECLARED_MODULE": 0,
        "MISSING_MODULE": 0,
        "UNEXPECTED_IMPORT": 0,
        "UNPARSABLE_MODULE": 0,
    }
    assert report.import_rules_declared is True


def test_no_import_rules_means_no_import_findings(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "import os\nimport sys\n")
    declared = DeclaredArchitecture(modules=("a",), allowed_imports=None)
    report = report_drift(tmp_path, declared)
    assert report.findings == ()
    assert report.import_rules_declared is False
    assert report.counts["UNEXPECTED_IMPORT"] == 0


def test_deterministic_repeat(tmp_path: Path) -> None:
    _write(tmp_path / "zebra.py", "import sys\n")
    _write(tmp_path / "apple.py", "import os\n")
    declared = DeclaredArchitecture(modules=("apple", "missing"), allowed_imports=None)
    first = report_drift(tmp_path, declared)
    second = report_drift(tmp_path, declared)
    assert first == second
    assert _kinds(first) == [
        ("MISSING_MODULE", "missing", None),
        ("UNDECLARED_MODULE", "zebra", None),
    ]


def test_sample_graph_fixture_only_unparsable_finding() -> None:
    # F-S5-4 repair: the fixture's declared modules and allowed imports
    # all match, so the only finding is the UNPARSABLE_MODULE for the
    # fixture's broken.py — previously this test asserted zero findings,
    # which hid the parse failure.
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "sample-graph"
    declared = DeclaredArchitecture(
        modules=("pkg", "pkg.a", "pkg.b", "pkg.c", "side_effect"),
        allowed_imports=frozenset(
            {
                ("pkg.a", "os"),
                ("pkg.a", "pkg.b"),
                ("pkg.a", "pkg.c"),
                ("pkg.b", "pkg.a"),
                ("side_effect", "pathlib"),
            }
        ),
    )
    report = report_drift(fixture, declared)
    assert _kinds(report) == [("UNPARSABLE_MODULE", "broken", None)]
    assert report.counts["UNPARSABLE_MODULE"] == 1
    assert report.import_rules_declared is True


def test_repo_declared_architecture_states_nothing() -> None:
    # docs/architecture.md names workstreams in prose only; it declares
    # no module names and no import rules, so the repo-own declaration
    # is empty modules with no import rules — a statement about the doc.
    declared = declared_architecture_for_this_repo()
    assert declared.modules == ()
    assert declared.allowed_imports is None
    report = report_drift(
        Path(__file__).resolve().parents[1] / "fixtures" / "sample-graph",
        declared,
    )
    assert report.import_rules_declared is False
    # F-S5-4 repair: the fixture's broken.py is also reported, as
    # UNPARSABLE_MODULE — it was invisible to drift before the repair.
    assert [f.kind for f in report.findings] == ["UNDECLARED_MODULE"] * 5 + ["UNPARSABLE_MODULE"]
    assert report.counts["UNEXPECTED_IMPORT"] == 0
    assert report.counts["UNPARSABLE_MODULE"] == 1


def test_declared_broken_module_is_unparsable_not_missing(tmp_path: Path) -> None:
    # F-S5-4 repair (S5 probe o1): a declared module whose file cannot
    # be parsed is present-but-broken, not missing — it gets ONLY an
    # UNPARSABLE_MODULE finding, with the parse error in the detail.
    _write(tmp_path / "broken.py", "def broken(:\n")
    declared = DeclaredArchitecture(modules=("broken",), allowed_imports=None)
    report = report_drift(tmp_path, declared)
    assert _kinds(report) == [("UNPARSABLE_MODULE", "broken", None)]
    assert "invalid syntax" in report.findings[0].detail
    assert report.counts["MISSING_MODULE"] == 0
    assert report.counts["UNPARSABLE_MODULE"] == 1


def test_undeclared_broken_module_is_unparsable(tmp_path: Path) -> None:
    # F-S5-4 repair: an undeclared broken module is no longer invisible
    # to drift — it is reported as UNPARSABLE_MODULE.
    _write(tmp_path / "broken.py", "def broken(:\n")
    _write(tmp_path / "good.py", "import os\n")
    declared = DeclaredArchitecture(modules=("good",), allowed_imports=None)
    report = report_drift(tmp_path, declared)
    assert _kinds(report) == [("UNPARSABLE_MODULE", "broken", None)]
    assert report.counts["UNPARSABLE_MODULE"] == 1


def test_counts_include_unparsable_module_kind(tmp_path: Path) -> None:
    # F-S5-4 repair: ``counts`` carries the fourth kind in fixed order.
    _write(tmp_path / "a.py", "import os\n")
    _write(tmp_path / "broken.py", "def broken(:\n")
    declared = DeclaredArchitecture(modules=("a", "ghost"), allowed_imports=None)
    report = report_drift(tmp_path, declared)
    assert report.counts == {
        "UNDECLARED_MODULE": 0,
        "MISSING_MODULE": 1,
        "UNEXPECTED_IMPORT": 0,
        "UNPARSABLE_MODULE": 1,
    }

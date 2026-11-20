"""Architecture drift reporting.

MIT-001 Slice S4. Standard library only, read-only: compares the S3 AST
import graph of a scanned tree against a declared architecture and
reports findings as data. It never raises on drift, never prints or
returns a pass/fail verdict, never enforces anything, never imports,
executes, or evaluates target code, never writes to the scanned tree,
and never touches the network.

Finding kinds, four (F-S5-4 repair: a fourth kind was added because
the S4 taxonomy had no slot for unparsable files, and drift was
silently dropping that information — this deliberately supersedes S4's
"exactly three kinds"):

- ``UNDECLARED_MODULE`` — a module in the graph that is not declared.
- ``MISSING_MODULE`` — a declared module that is not in the graph.
- ``UNPARSABLE_MODULE`` — a ``.py`` file present in the scanned tree
  that could not be decoded or parsed. A declared module whose file is
  unparsable gets ONLY this finding, never also ``MISSING_MODULE`` —
  present-but-broken is not missing.
- ``UNEXPECTED_IMPORT`` — an edge whose (importer, imported) pair is not
  in ``allowed_imports``. Produced ONLY when ``allowed_imports`` is not
  ``None``. When it is ``None``, no import rules were declared, no import
  findings are produced, and the report states that via
  ``import_rules_declared == False``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .graph import build_import_graph, module_name_for_path
from .inventory import TOOL_NAME, TOOL_VERSION, Provenance

__all__ = [
    "DeclaredArchitecture",
    "DriftFinding",
    "DriftReport",
    "declared_architecture_for_this_repo",
    "report_drift",
]

FindingKind = Literal[
    "UNDECLARED_MODULE", "MISSING_MODULE", "UNPARSABLE_MODULE", "UNEXPECTED_IMPORT"
]

FINDING_KINDS: tuple[FindingKind, ...] = (
    "UNDECLARED_MODULE",
    "MISSING_MODULE",
    "UNEXPECTED_IMPORT",
    "UNPARSABLE_MODULE",
)


@dataclass(frozen=True)
class DeclaredArchitecture:
    """What the architecture declares, as data.

    ``modules`` are dotted module names expected in the graph.
    ``allowed_imports`` is the set of permitted (importer, imported)
    pairs, or ``None`` when no import rules were declared — a legitimate,
    distinct state, not an empty rule set.
    """

    modules: tuple[str, ...] = ()
    allowed_imports: frozenset[tuple[str, str]] | None = None


@dataclass(frozen=True)
class DriftFinding:
    """One drift observation. Data only — never a verdict."""

    kind: FindingKind
    module: str
    imported: str | None = None
    detail: str = ""


@dataclass(frozen=True)
class DriftReport:
    """Complete result of one drift report."""

    root: str
    findings: tuple[DriftFinding, ...] = ()
    import_rules_declared: bool = False
    provenance: Provenance | None = None

    @property
    def counts(self) -> dict[str, int]:
        """Finding counts by kind, in fixed kind order."""
        return {kind: sum(1 for f in self.findings if f.kind == kind) for kind in FINDING_KINDS}


def report_drift(root: str | Path, declared: DeclaredArchitecture) -> DriftReport:
    """Report drift between the import graph under ``root`` and ``declared``.

    Built on the S3 ``build_import_graph()`` — no second walker, no
    re-parsing. Findings are sorted deterministically by (kind, module,
    imported, detail). A declared module whose file could not be parsed
    is reported ``UNPARSABLE_MODULE`` only, never ``MISSING_MODULE``.
    Drift never raises and never produces a verdict;
    it is reported in the returned findings.
    """
    graph = build_import_graph(root)
    declared_modules = set(declared.modules)
    graph_modules = {module.name for module in graph.modules}
    root_name = Path(graph.root).name

    findings: list[DriftFinding] = []
    unparsable_modules: set[str] = set()
    for item in graph.unparsable:
        name = module_name_for_path(item.relative_path, root_name)
        unparsable_modules.add(name)
        findings.append(
            DriftFinding(
                "UNPARSABLE_MODULE",
                name,
                None,
                f"Module {name!r} is present but could not be parsed: {item.error}",
            )
        )
    for name in sorted(graph_modules - declared_modules):
        findings.append(
            DriftFinding(
                "UNDECLARED_MODULE",
                name,
                None,
                f"Module {name!r} is present in the import graph but not declared.",
            )
        )
    for name in sorted(declared_modules - graph_modules - unparsable_modules):
        findings.append(
            DriftFinding(
                "MISSING_MODULE",
                name,
                None,
                f"Module {name!r} is declared but not present in the import graph.",
            )
        )
    import_rules_declared = declared.allowed_imports is not None
    if declared.allowed_imports is not None:
        allowed = declared.allowed_imports
        for importer, imported in graph.edges:
            if (importer, imported) not in allowed:
                findings.append(
                    DriftFinding(
                        "UNEXPECTED_IMPORT",
                        importer,
                        imported,
                        f"Import {importer!r} -> {imported!r} is not in the declared "
                        "allowed imports.",
                    )
                )

    findings.sort(key=lambda f: (f.kind, f.module, f.imported or "", f.detail))
    return DriftReport(
        root=graph.root,
        findings=tuple(findings),
        import_rules_declared=import_rules_declared,
        provenance=Provenance(TOOL_NAME, TOOL_VERSION, graph.root),
    )


def declared_architecture_for_this_repo() -> DeclaredArchitecture:
    """Declared architecture of this repository, as stated in the doc.

    Grounded ONLY in ``docs/architecture.md`` as it stands: the doc
    names logical workstreams in prose ("Foundation", "Repository",
    "Memory", "Research", "Operations", "Evaluation", "Adapters") and
    states a dependency policy (standard library first; runtime
    dependencies only after a capability-specific ADR), but it declares
    NO dotted module names and NO import rules. No module names or
    rules are inferred from the workstream names, from other docs, or
    from judgement — the doc states none, so the architecture is empty
    modules with ``allowed_imports=None``. That is a statement about
    the doc, not about the code: compared against this declaration,
    every module in the graph is reported as ``UNDECLARED_MODULE`` and
    no import findings are produced, which reports the doc's silence
    rather than a defect in the code.
    """
    return DeclaredArchitecture(modules=(), allowed_imports=None)

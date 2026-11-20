# Architecture

## Purpose

MIT-001 provides reusable intelligence capabilities behind explicit, versioned interfaces. It is a library/toolkit, not an agent runtime or authority plane.

## Logical workstreams

- **Foundation:** typed contracts, configuration boundaries, deterministic utilities.
- **Repository:** file inventory, language-aware parsing, dependency and change-graph observations.
- **Memory:** provider-neutral chunk, metadata, retrieval, and provenance contracts.
- **Research:** source adapters, capture metadata, evidence normalization, and citation provenance.
- **Operations:** structured logs, metrics, traces, health observations, and bounded diagnostics.
- **Evaluation:** fixtures, deterministic test corpora, quality metrics, regression reports.
- **Adapters:** narrow consumer-facing interfaces, initially miniMuse.

## Dependency policy

The core package starts with the Python standard library. Optional development tooling is isolated in the `dev` extra. Add runtime dependencies only after a capability-specific ADR records necessity, alternatives, security implications, and measurable acceptance criteria.

Tree-sitter, NetworkX, Pydantic, Qdrant, and agent orchestration frameworks are candidates, not approved baseline dependencies.

## Data flow

Inputs are treated as untrusted. Adapters normalize inputs into typed contracts; capability modules produce observations with provenance; consumers decide what to do. No output from MIT-001 changes authorization state or triggers execution.

## Quality attributes

- Deterministic behavior where feasible
- Explicit provenance and confidence
- Bounded resource use and cancellation
- No implicit network access
- No side effects in analysis paths
- Stable, versioned public contracts

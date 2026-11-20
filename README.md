# Muse Intelligence Toolkit (MIT-001)

**Status:** Repository scaffold / specification baseline  
**Version:** 0.1.0  
**Runtime target:** Python 3.11+  
**Primary consumer:** miniMuse (through versioned, provider-neutral contracts)

MIT-001 is a standalone Python toolkit for deterministic repository intelligence, bounded memory retrieval, research evidence handling, operational telemetry, and evaluation. It supplies observations and recommendations; it does not grant authority or execute governed work.

## Scope

Initial workstreams:

1. Foundation and shared contracts
2. Repository structure and change intelligence
3. Memory indexing and retrieval abstractions
4. Research source and evidence handling
5. Operational telemetry and health observations
6. Evaluation datasets, metrics, and regression harnesses
7. A narrow miniMuse adapter

Implementation order is intentionally conservative: repository intelligence, architecture-drift detection, evaluation harness, then semantic-memory capabilities.

## Governance invariants

- MIT-001 is not an authorization authority.
- An observation, score, recommendation, or eligibility result is never an authorization.
- No autonomous repository writes, deployments, publishing, external outreach, financial actions, or credential handling.
- No autonomous fan-out or agent-to-agent delegation.
- No duplicate governance, execution, queue, or evidence ledger.
- miniMuse remains an intake/planning/observation consumer; miniGovern remains the authorization authority.
- No miniCube dependency.
- No vector database or orchestration framework until a measured requirement justifies it.

## Repository status

This repository currently establishes the project boundary and package layout. It does not claim that any capability is implemented, tested, or production-ready. CI workflows are intentionally omitted from this initial scaffold to avoid triggering automation before a separately reviewed CI authorization.

## Development

The project targets Python 3.11+. See [Architecture](docs/architecture.md), [Governance](docs/governance.md), [Security](docs/security.md), and [Roadmap](docs/roadmap.md).

License: UNLICENSED - all rights reserved. No license is granted; license selection is pending. Do not infer permission to reuse or redistribute this code.

# Roadmap

This roadmap is a planning artifact, not an authorization to execute any phase.

## Proposed sequence

1. **Repository intelligence:** deterministic inventory, language detection, dependency manifests, and change summaries.
2. **Architecture drift:** compare declared architecture constraints with observable repository structure; report evidence and uncertainty.
3. **Evaluation harness:** fixtures, golden cases, regression metrics, and reproducible reports.
4. **Memory contracts:** provider-neutral document/chunk/retrieval interfaces with provenance.
5. **Research and operations:** source adapters and telemetry contracts only after threat-model and data-governance review.
6. **miniMuse adapter:** consume stable contracts without transferring authority or credentials.

## Exit criteria

Each capability requires:
- a bounded specification and explicit authorization;
- threat model and failure-mode analysis;
- typed public contracts and deterministic unit tests;
- integration tests with controlled fixtures;
- measured performance and resource limits;
- documented limitations and evidence;
- independent assessment before any production claim.

## Deferred

No vector database, autonomous agent orchestration, background worker, cloud service, CI workflow, deployment, or miniSuite-wide integration is part of this scaffold.

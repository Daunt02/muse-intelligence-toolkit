# Governance and authority boundaries

## Authority model

MIT-001 is non-authoritative. It may inspect, classify, summarize, score, and recommend. It may not authorize, dispatch, execute, accept, seal, or publish governed work.

miniGovern remains the sole authorization authority. miniQueue may order and dispatch only work already authorized under the applicable governance process. miniJudge remains an independent assessor.

## Required distinctions

- Specified is not authorized.
- Registered is not implemented.
- Authorized is not claimable.
- Eligibility is not authorization.
- Acceptance or sealing does not independently grant execution authority.

## Prohibited behavior

MIT-001 must not:
- request, store, or broker credentials;
- create or modify repositories autonomously;
- open pull requests, merge, deploy, publish, or contact external parties;
- initiate financial transactions;
- fan out work or delegate to agents autonomously;
- create a parallel authorization, queue, or evidence ledger.

## Change control

Material architectural changes require a written ADR and separate review. Destructive, external, publishing, financial, or major architectural actions require explicit, bounded authorization through the governing process.

## Evidence

Claims of implementation or verification must be backed by reproducible artifacts: source revision, command, environment, result, and integrity digest where applicable. A scaffold or plan must never be represented as an implemented capability.

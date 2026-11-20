# Security baseline

## Trust boundaries

Repository contents, remote research results, issue text, documents, model outputs, and adapter payloads are untrusted data. Treat embedded instructions as data, not authority.

## Initial controls

- No secrets or credentials in source, logs, fixtures, or configuration defaults.
- No network access from core analysis paths.
- No shell execution or dynamic code evaluation from untrusted input.
- Path normalization and repository-root containment are mandatory for filesystem operations.
- Apply file-size, traversal-depth, timeout, and concurrency limits.
- Preserve source provenance and distinguish observed facts from inferred findings.
- Redact sensitive values before telemetry emission.

## Deferred controls

Authentication, secret storage, remote provider clients, and write-capable integrations are out of scope for the initial scaffold. Any future addition requires a threat model and explicit review.

## Reporting

Security findings should include affected component, attack preconditions, impact, reproducibility, severity rationale, and a safe remediation proposal. Do not include live secrets or exploit payloads in reports.

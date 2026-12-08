# Security Policy

## Reporting a vulnerability
Open a private security advisory on the project's GitHub repository
("Security" tab -> "Report a vulnerability"). Do not file public issues for
vulnerabilities. Expect an acknowledgement within 7 days.

## Scope
See `docs/security/security-boundary.md` for the honest threat model, including
what OBSYDIAN OS does NOT protect against (owner with physical access).

## Rules for contributors
- No secrets in the repository. CI fails on hardcoded key material patterns.
- Privileged operations go through the privileged broker allowlist only.
- A security feature is not "Tested" until its enforcement has a failing-case test.

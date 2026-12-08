# ADR-003: Privileged-operation broker

Status: Accepted; policy engine implemented in Phase 1, daemon in Phase 3.

- The broker never executes shell strings. Each operation is a named, typed, allowlisted entry in
  `services/privileged-broker/policy/operations.toml`.
- Decision logic (`obsydian_broker.engine`) is a pure function of (request, caller class, admin session, time)
  so it is fully unit-testable without root or D-Bus.
- Admin Mode = time-limited session (max 900 s), explicit authentication supplied by Polkit in Phase 3.
- Callers of class `ai-service` can only call operations flagged `ai_callable`, and those still need a user
  confirmation token. They can never trigger admin-only operations.
- Every decision is appended to a hash-chained audit log (tamper-evident, not tamper-proof against root).
- Language: the Phase 1 reference engine is Python (stdlib only) so the policy is verified now.
  The production daemon is planned in Rust; the engine's tests become the conformance suite for the port.

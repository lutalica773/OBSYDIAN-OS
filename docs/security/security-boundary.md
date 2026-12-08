# Security boundary (honest statement)

## Phase 1 actually configured
- Image ships with SELinux enforcing (verified at boot by CI, once it runs).
- Default user is created **without** `wheel`, so no sudo (checked by boot test).
- `/usr` is read-only under ostree (checked by boot test).
- Broker policy engine refuses unknown operations, shell metacharacters, expired admin sessions and AI admin calls (unit-tested).

## Not yet implemented (do not assume)
Secure Boot signing, signed images, TPM measurements, module signing, kernel lockdown, Polkit integration,
broker daemon, firewall policy, encrypted storage, recovery authentication, audit log shipping.

## What we cannot protect against
An owner with physical access can change firmware settings, enroll Secure Boot keys, boot external media or
reinstall. Mitigations (firmware password, owned Secure Boot keys, TPM-sealed disk keys, boot restrictions) will be
documented as guidance in Phase 3; they reduce, not eliminate, this risk.
Audit logs are tamper-evident via hash chaining; root on a running system can still delete them.

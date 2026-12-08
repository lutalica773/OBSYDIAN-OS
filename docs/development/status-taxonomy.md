# Status taxonomy

Each feature has exactly one highest status. Statuses are cumulative.

| Status | Meaning | Required evidence |
|---|---|---|
| Implemented | Code/config exists in the repo | Merged files |
| Tested | Automated tests pass, including failure cases | CI/test log |
| Hardware validated | Verified on named physical hardware | Entry in `docs/hardware/compatibility-matrix.md` |
| Production ready | Security audit, update/rollback proof, docs, release checklist | Phase 8 sign-off |

Special rule: an image is "bootable" only after the CI `boot-test` job has passed for that exact digest.
A VM boot is not hardware validation.

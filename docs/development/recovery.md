# OBSYDIAN Recovery

| Capability | Status |
|---|---|
| `obsydian-recovery status / rollback / diagnostics / check-boot / reinstall-help` in the installed OS | Implemented, unit-tested (fake runner); present in image; verified in the VM suite when CI runs |
| Previous deployment selectable at boot (bootc keeps the prior deployment in the boot menu) | Provided by bootc/ostree; rollback verified by the VM suite |
| Failed-update recovery | Power loss during update + completion tested in CI |
| Boot repair, reinstall keeping user data, encrypted disks | Via the installer ISO's rescue mode / custom storage screen: documented (`obsydian-recovery reinstall-help`), **not automated, not tested** |
| Standalone bootable OBSYDIAN Recovery environment (own boot entry/image) | **Not implemented** |
The tool never formats or repartitions anything and never reads home directories (diagnostics bundle = system state and logs only).

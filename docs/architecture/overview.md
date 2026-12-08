# OBSYDIAN OS architecture overview

```
GitHub CI ──build──> OCI image (Kinoite + OBSYDIAN layer) ──bootc-image-builder──> qcow2/ISO
                              │
                  signed registry image ──bootc upgrade──> installed system (rollback = previous deployment)

Desktop apps (Qt6/QML, later) ──D-Bus──> services (broker, performance, update, ai) ──Polkit──> privileged broker
```

| Path | Phase 1 content |
|---|---|
| `build/image/` | Containerfile, bootc-image-builder config template, overlay files, base digest lock |
| `branding/` | names, palette, logo, wallpaper |
| `services/privileged-broker/` | working policy engine + tests |
| `scripts/` | validation, config rendering, base pinning, boot test |
| `tests/` | unit + security tests |
| other dirs | reserved, README only |

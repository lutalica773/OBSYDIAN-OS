#!/usr/bin/env python3
"""Rewrite an upstream os-release with OBSYDIAN OS identity, keeping upstream facts."""
import argparse
import re
import sys

def parse(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        m = re.match(r'^([A-Z_][A-Z0-9_]*)=(.*)$', line.strip())
        if m:
            v = m.group(2)
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            out[m.group(1)] = v
    return out

def render(upstream: dict, os_id: str, version: str, commit: str) -> str:
    if not re.fullmatch(r'[a-z][a-z0-9._-]*', os_id):
        raise ValueError(f"invalid os id: {os_id!r}")
    if not re.fullmatch(r'[0-9A-Za-z._+-]+', version):
        raise ValueError(f"invalid version: {version!r}")
    if not re.fullmatch(r'[0-9A-Za-z._-]+', commit):
        raise ValueError(f"invalid commit: {commit!r}")
    up_id = upstream.get("ID", "unknown")
    like = ["fedora"] if up_id == "fedora" else [up_id] + upstream.get("ID_LIKE", "").split()
    # os_id may be "fedora" as a tooling-compat fallback (ADR-001 R-001); user-facing NAME stays OBSYDIAN OS.
    lines = [
        'NAME="OBSYDIAN OS"',
        f'PRETTY_NAME="OBSYDIAN OS {version}"',
        f"ID={os_id}",
        f'ID_LIKE="{" ".join(dict.fromkeys(like))}"',
        f'VERSION_ID={upstream.get("VERSION_ID", "0")}',
        f'VERSION="{version}"',
        'VARIANT="KDE Plasma"',
        "VARIANT_ID=kde",
        "LOGO=obsydian-logo",
        f"BUILD_ID={commit}",
        "OBSYDIAN_VERSION=" + version,
        f'OBSYDIAN_UPSTREAM_BASE="{upstream.get("PRETTY_NAME", up_id)}"',
        f"OBSYDIAN_UPSTREAM_ID={up_id}",
        'OBSYDIAN_NOTICE="Built on Fedora Atomic Desktops and the Linux kernel; see /usr/share/obsydian/branding and THIRD_PARTY_NOTICES.md"',
    ]
    return "\n".join(lines) + "\n"

def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--os-id", default="obsydian")
    p.add_argument("--version", default="0.1.0-dev")
    p.add_argument("--commit", default="unknown")
    a = p.parse_args()
    with open(a.inp, encoding="utf-8") as f:
        up = parse(f.read())
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(render(up, a.os_id, a.version, a.commit))
    return 0

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Render the bootc-image-builder config with an SSH public key. Never embeds passwords."""
import argparse
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "build/image/bib-config.template.toml"
KEY_RE = re.compile(r'^(ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(256|384|521)) [A-Za-z0-9+/=]+( [^\n"\\]*)?$')

def render(pubkey: str, dev_admin: bool, serial_console: bool = False, ci_admin: bool = False) -> str:
    pubkey = pubkey.strip()
    if not KEY_RE.match(pubkey):
        raise ValueError("not a valid single-line SSH public key")
    groups = '"wheel"' if dev_admin else ""
    out = TEMPLATE.read_text().replace("@PUBKEY@", pubkey).replace("@GROUPS@", groups)
    if ci_admin:  # CI ONLY: second account used to run root-requiring checks; the standard user stays unprivileged
        out += f'\n[[customizations.user]]\nname = "citest"\nkey = "{pubkey}"\ngroups = ["wheel"]\n'
    if serial_console:  # CI only: lets the boot test capture the kernel/boot log
        out += '\n[customizations.kernel]\nappend = "console=ttyS0,115200"\n'
    return out

def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--pubkey", required=True, help="path to .pub file")
    p.add_argument("--out", required=True)
    p.add_argument("--dev-admin", action="store_true", help="add wheel group (DEV ONLY)")
    p.add_argument("--serial-console", action="store_true", help="CI only: console=ttyS0")
    p.add_argument("--ci-admin", action="store_true", help="CI only: add 'citest' wheel account")
    a = p.parse_args()
    Path(a.out).write_text(render(Path(a.pubkey).read_text(), a.dev_admin, a.serial_console, a.ci_admin))
    return 0

if __name__ == "__main__":
    sys.exit(main())

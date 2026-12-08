#!/usr/bin/env python3
"""Static repository validation: structure, branding, build files, secrets, syntax."""
from __future__ import annotations
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = [
    "README.md", "LICENSE", "SECURITY.md", "CONTRIBUTING.md", "THIRD_PARTY_NOTICES.md",
    "docs/architecture/adr/0001-linux-foundation.md", "docs/security/security-boundary.md",
    "docs/development/status-taxonomy.md", "branding/names.json", "branding/palette.json",
    "build/image/Containerfile", "build/image/base-image.lock", "build/image/bib-config.template.toml",
    ".github/workflows/build-image.yml", "services/privileged-broker/policy/operations.toml",
]
USER_FACING = ["branding", "build/image/files", "build/image/Containerfile"]
SECRET_PATTERNS = [r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"AKIA[0-9A-Z]{16}", r"sk-[A-Za-z0-9]{32,}",
                   r"(?i)(password|api[_-]?key|secret)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"]

def check() -> list[str]:
    errs: list[str] = []
    for r in REQUIRED:
        if not (ROOT / r).is_file():
            errs.append(f"missing required file: {r}")
    # names
    try:
        names = json.loads((ROOT / "branding/names.json").read_text())
        if names["os"] != "OBSYDIAN OS" or names["ai"] != "OBSYDI AI":
            errs.append("branding/names.json: wrong product names")
    except Exception as e:
        errs.append(f"names.json: {e}")
    # forbidden terms in user-facing files
    terms = [t.strip() for t in (ROOT / "branding/forbidden-terms.txt").read_text().splitlines()
             if t.strip() and not t.startswith("#")]
    for rel in USER_FACING:
        base = ROOT / rel
        for f in ([base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file())):
            if f.name == "forbidden-terms.txt":
                continue
            txt = f.read_text(errors="ignore").lower()
            for t in terms:
                if t.lower() in txt:
                    errs.append(f"forbidden term {t!r} in {f.relative_to(ROOT)}")
    # JSON / TOML parse
    for f in ROOT.rglob("*.json"):
        try: json.loads(f.read_text())
        except Exception as e: errs.append(f"invalid JSON {f.relative_to(ROOT)}: {e}")
    for f in ROOT.rglob("*.toml"):
        if f.name == "bib-config.template.toml":
            continue  # contains @PLACEHOLDER@ tokens, validated by rendering tests
        try: tomllib.loads(f.read_text())
        except Exception as e: errs.append(f"invalid TOML {f.relative_to(ROOT)}: {e}")
    # workflow YAML
    try:
        import yaml  # type: ignore
        for f in (ROOT / ".github/workflows").glob("*.yml"):
            yaml.safe_load(f.read_text())
    except ImportError:
        pass
    except Exception as e:
        errs.append(f"invalid workflow YAML: {e}")
    # Containerfile invariants
    cf = (ROOT / "build/image/Containerfile").read_text()
    for needle in ['containers.bootc="1"', "FROM ${BASE_IMAGE}", "bootc container lint", "SELINUX=enforcing"]:
        if needle not in cf:
            errs.append(f"Containerfile missing: {needle}")
    # color scheme in sync with palette
    if subprocess.run([sys.executable, str(ROOT / "scripts/gen_color_scheme.py"), "--check"]).returncode != 0:
        errs.append("ObsydianDark.colors out of sync with branding/palette.json (run scripts/gen_color_scheme.py)")
    # standard user must not be wheel by default
    tpl = (ROOT / "build/image/bib-config.template.toml").read_text()
    if "wheel" in re.sub(r"#.*", "", tpl):
        errs.append("bib template must not grant wheel by default")
    # secrets
    for f in ROOT.rglob("*"):
        if f.is_file() and ".git/" not in str(f) and f.suffix not in {".svg"} and "tests" not in f.parts \
                and f.name != "validate_repo.py":
            txt = f.read_text(errors="ignore")
            for pat in SECRET_PATTERNS:
                if re.search(pat, txt):
                    errs.append(f"possible secret in {f.relative_to(ROOT)}")
    # shell syntax
    for f in (ROOT / "scripts").glob("*.sh"):
        if subprocess.run(["bash", "-n", str(f)]).returncode != 0:
            errs.append(f"shell syntax error: {f.name}")
    return errs

def main() -> int:
    errs = check()
    for e in errs:
        print("FAIL:", e)
    print("repo validation:", "FAILED" if errs else "OK")
    return 1 if errs else 0

if __name__ == "__main__":
    sys.exit(main())

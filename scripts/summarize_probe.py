#!/usr/bin/env python3
"""Summarise installer resource probes: which (RAM, disk) combinations installed successfully.

Reads <dir>/*/iso-install-report.json (written by iso_install_test.py) and writes probe-summary.json / probe-summary.md.
Reports only what was measured; a combination that was not run is not listed.
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

def load(probe_dir: Path) -> list[dict]:
    rows = []
    for rpt in sorted(probe_dir.glob("*/iso-install-report.json")):
        try:
            d = json.loads(rpt.read_text())
        except ValueError:
            continue
        cfg = d.get("config", {})
        inst = next((p for p in d.get("phases", []) if p["name"] == "unattended_install"), None)
        secs = None
        if inst:
            m = re.search(r"seconds=(\d+)", inst.get("detail", ""))
            secs = int(m.group(1)) if m else None
        rows.append({"memory_mb": cfg.get("memory_mb"), "disk_gb": cfg.get("disk_gb"), "autopart": cfg.get("autopart", "plain"),
                     "result": inst["status"] if inst else "not-run", "install_seconds": secs,
                     "out_of_space_seen": "out_of_space_in_log=True" in (inst or {}).get("detail", ""),
                     "detail": (inst or {}).get("detail", "")[:200]})
    return sorted(rows, key=lambda r: (r["memory_mb"] or 0, r["disk_gb"] or 0, r["autopart"]))

def minimums(rows: list[dict]) -> dict:
    ok = [r for r in rows if r["result"] == "pass"]
    return {"smallest_passing_memory_mb": min((r["memory_mb"] for r in ok), default=None),
            "smallest_passing_disk_gb": min((r["disk_gb"] for r in ok), default=None),
            "note": "minimum of the combinations that were actually tested, not a proven lower bound"}

def to_markdown(rows: list[dict], mins: dict) -> str:
    out = ["| RAM (MiB) | Disk (GB) | Partitioning | Result | Install time (s) | Out-of-space in log |", "|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['memory_mb']} | {r['disk_gb']} | {r['autopart']} | {r['result']} | {r['install_seconds'] or '-'} | {'yes' if r['out_of_space_seen'] else 'no'} |")
    out += ["", f"Smallest passing RAM among tested: {mins['smallest_passing_memory_mb']} MiB; smallest passing disk: {mins['smallest_passing_disk_gb']} GB.",
            mins["note"]]
    return "\n".join(out) + "\n"

def main(argv=None) -> int:
    d = Path((argv or sys.argv[1:] or ["iso-probe"])[0])
    rows = load(d)
    mins = minimums(rows)
    (d / "probe-summary.json").write_text(json.dumps({"results": rows, **mins}, indent=2))
    md = to_markdown(rows, mins)
    (d / "probe-summary.md").write_text(md)
    print(md)
    return 0

if __name__ == "__main__":
    sys.exit(main())

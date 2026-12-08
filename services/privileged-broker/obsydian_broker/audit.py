"""Hash-chained JSON-lines audit log. Tamper-EVIDENT (edits/deletions in the middle are detected);
root on a live system can still truncate or delete the file (see docs/security/security-boundary.md)."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

GENESIS = "0" * 64

class AuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._last = GENESIS
        if self.path.exists():
            ok, n = self.verify(self.path)
            if not ok:
                raise ValueError("existing audit log failed verification; refusing to append")
            lines = self.path.read_text().splitlines()
            if lines:
                self._last = json.loads(lines[-1])["hash"]

    @staticmethod
    def _digest(prev: str, body: dict) -> str:
        return hashlib.sha256((prev + json.dumps(body, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()

    def append(self, body: dict) -> str:
        h = self._digest(self._last, body)
        rec = {"prev": self._last, "body": body, "hash": h}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
            f.flush()
        self._last = h
        return h

    @classmethod
    def verify(cls, path: str | Path) -> tuple[bool, int]:
        prev = GENESIS
        n = 0
        for line in Path(path).read_text().splitlines():
            try:
                rec = json.loads(line)
                if rec["prev"] != prev or rec["hash"] != cls._digest(prev, rec["body"]):
                    return False, n
            except (ValueError, KeyError, TypeError):
                return False, n
            prev = rec["hash"]
            n += 1
        return True, n

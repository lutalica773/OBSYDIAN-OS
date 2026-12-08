"""Time-limited Administrative Mode sessions. Authentication itself is Polkit's job (Phase 3);
this module only tracks that it happened and enforces expiry."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass
class _Session:
    expires_at: float

class AdminSessions:
    def __init__(self, max_seconds: int = 900):
        self.max_seconds = max_seconds
        self._s: dict[int, _Session] = {}

    def start(self, uid: int, now: float, ttl: int | None = None) -> float:
        ttl = self.max_seconds if ttl is None else ttl
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        ttl = min(ttl, self.max_seconds)          # can never exceed the cap
        self._s[uid] = _Session(now + ttl)
        return now + ttl

    def end(self, uid: int) -> None:
        self._s.pop(uid, None)

    def is_active(self, uid: int, now: float) -> bool:
        s = self._s.get(uid)
        if s is None:
            return False
        if now >= s.expires_at:
            del self._s[uid]                       # automatic expiration
            return False
        return True

    def remaining(self, uid: int, now: float) -> float:
        return max(0.0, self._s[uid].expires_at - now) if self.is_active(uid, now) else 0.0

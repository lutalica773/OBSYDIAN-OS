"""Pure decision engine: (request, session state, time) -> verdict. Executes nothing."""
from __future__ import annotations
import enum
import hmac
import secrets
from dataclasses import dataclass, field

from .audit import AuditLog
from .registry import ParamError, Registry
from .session import AdminSessions

CALLER_USER = "user-app"
CALLER_AI = "ai-service"
_KNOWN_CALLERS = {CALLER_USER, CALLER_AI}

class Verdict(enum.Enum):
    ALLOW = "allow"
    DENY = "deny"
    NEEDS_ADMIN = "needs_admin"
    NEEDS_CONFIRMATION = "needs_confirmation"

@dataclass(frozen=True)
class Request:
    caller_class: str
    uid: int
    operation: str
    params: dict = field(default_factory=dict)
    confirmation_token: str | None = None

@dataclass(frozen=True)
class Decision:
    verdict: Verdict
    reason: str
    preview: str | None = None
    confirmation_token: str | None = None

class Engine:
    def __init__(self, registry: Registry, sessions: AdminSessions, audit: AuditLog):
        self.registry, self.sessions, self.audit = registry, sessions, audit
        self._tokens: dict[str, list] = {}  # token -> [uid, op, params, expiry, approved]

    def decide(self, req: Request, now: float) -> Decision:
        d = self._decide(req, now)
        self.audit.append({"t": now, "caller": req.caller_class, "uid": req.uid, "op": str(req.operation)[:80],
                           "verdict": d.verdict.value, "reason": d.reason})
        return d

    def _deny(self, reason: str) -> Decision:
        return Decision(Verdict.DENY, reason)

    def _decide(self, req: Request, now: float) -> Decision:
        if req.caller_class not in _KNOWN_CALLERS:
            return self._deny("unknown caller class")
        if not isinstance(req.uid, int) or isinstance(req.uid, bool) or req.uid < 0:
            return self._deny("invalid uid")
        if req.uid == 0 and req.caller_class == CALLER_AI:
            return self._deny("ai-service may not act as root")
        op = self.registry.get(req.operation)
        if op is None:
            return self._deny("operation not in allowlist")
        try:
            params = op.validate_params(req.params)
        except ParamError as e:
            return self._deny(f"invalid params: {e}")
        preview = op.preview(params)

        if req.caller_class == CALLER_AI:
            if not op.ai_callable or op.requires_admin:
                return Decision(Verdict.DENY, "operation not permitted for ai-service", preview)
            return self._confirm_flow(req, op.id, params, preview, now)

        if op.requires_admin and not self.sessions.is_active(req.uid, now):
            return Decision(Verdict.NEEDS_ADMIN, "Administrative Mode required", preview)
        return Decision(Verdict.ALLOW, "authorized", preview)

    def approve(self, token: str, uid: int, now: float) -> bool:
        """Called ONLY from the trusted user-facing interface (a human clicked 'Apply').
        The ai-service has no access to this method's channel, so it cannot self-approve."""
        t = self._tokens.get(token)
        if t is None or now >= t[3] or t[0] != uid:
            return False
        t[4] = True
        self.audit.append({"t": now, "uid": uid, "op": t[1], "verdict": "user_approved", "reason": "confirmation approved"})
        return True

    def _confirm_flow(self, req, op_id, params, preview, now) -> Decision:
        key = tuple(sorted(params.items()))
        if req.confirmation_token is None:
            tok = secrets.token_hex(16)
            self._tokens[tok] = [req.uid, op_id, key, now + self.registry.confirmation_ttl_seconds, False]
            return Decision(Verdict.NEEDS_CONFIRMATION, "user must approve this change in the trusted UI", preview, tok)
        stored = None
        for t, v in list(self._tokens.items()):
            if hmac.compare_digest(t, str(req.confirmation_token)):
                stored = (t, v)
        if stored is None:
            return Decision(Verdict.DENY, "invalid confirmation token", preview)
        tok, (uid, o, k, exp, approved) = stored
        if not approved:
            return Decision(Verdict.DENY, "confirmation not approved by the user", preview)
        del self._tokens[tok]                                  # single use
        if now >= exp:
            return Decision(Verdict.DENY, "confirmation expired", preview)
        if (uid, o, k) != (req.uid, op_id, key):
            return Decision(Verdict.DENY, "confirmation does not match request", preview)
        return Decision(Verdict.ALLOW, "user-confirmed", preview)

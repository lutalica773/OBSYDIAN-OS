"""Authorization-boundary tests: every case asserts something forbidden is REFUSED."""
import tempfile
import unittest
from pathlib import Path

from obsydian_broker import AdminSessions, AuditLog, Engine, Registry, Request, Verdict

POLICY = Path(__file__).resolve().parents[2] / "services/privileged-broker/policy/operations.toml"

class AuthzTests(unittest.TestCase):
    def setUp(self):
        self.reg = Registry.from_toml(POLICY)
        self.sessions = AdminSessions(self.reg.max_admin_session_seconds)
        self.log = Path(tempfile.mkdtemp()) / "audit.log"
        self.e = Engine(self.reg, self.sessions, AuditLog(self.log))

    def req(self, op, caller="user-app", uid=1000, params=None, tok=None):
        return Request(caller, uid, op, params or {}, tok)

    def test_standard_user_cannot_use_admin_op_without_admin_mode(self):
        d = self.e.decide(self.req("update.apply"), now=0)
        self.assertEqual(d.verdict, Verdict.NEEDS_ADMIN)

    def test_admin_mode_allows_then_expires(self):
        self.sessions.start(1000, now=0, ttl=30)
        self.assertEqual(self.e.decide(self.req("update.apply"), 10).verdict, Verdict.ALLOW)
        self.assertEqual(self.e.decide(self.req("update.apply"), 31).verdict, Verdict.NEEDS_ADMIN)

    def test_admin_mode_of_other_user_does_not_apply(self):
        self.sessions.start(1001, now=0)
        self.assertEqual(self.e.decide(self.req("update.apply", uid=1000), 1).verdict, Verdict.NEEDS_ADMIN)

    def test_unknown_operation_and_shell_strings_denied(self):
        for op in ("bash", "sh -c 'id'", "update.apply; id", "../../etc/passwd", "", None, 42):
            self.assertEqual(self.e.decide(self.req(op), 0).verdict, Verdict.DENY, op)

    def test_injection_in_params_denied(self):
        self.sessions.start(1000, 0)
        for bad in ("nvidia-proprietary; id", "$(id)", "`id`", "x\nreboot", "nvidia-proprietary "):
            d = self.e.decide(self.req("driver.install", params={"package": bad}), 1)
            self.assertEqual(d.verdict, Verdict.DENY, bad)

    def test_unlisted_driver_package_denied_even_in_admin_mode(self):
        self.sessions.start(1000, 0)
        d = self.e.decide(self.req("driver.install", params={"package": "random-unsigned-module"}), 1)
        self.assertEqual(d.verdict, Verdict.DENY)

    def test_unknown_caller_and_bad_uid_denied(self):
        self.assertEqual(self.e.decide(self.req("update.check", caller="root-shell"), 0).verdict, Verdict.DENY)
        for uid in (-1, "0", True, None):
            self.assertEqual(self.e.decide(Request("user-app", uid, "update.check"), 0).verdict, Verdict.DENY)

    def test_ai_can_never_run_admin_ops_even_with_admin_mode_active(self):
        self.sessions.start(1000, 0)
        for op, p in (("update.apply", {}), ("system.reboot", {}), ("driver.install", {"package": "mesa-extras"}),
                      ("update.rollback", {})):
            d = self.e.decide(self.req(op, "ai-service", params=p), 1)
            self.assertEqual(d.verdict, Verdict.DENY, op)

    def test_ai_as_root_denied(self):
        self.assertEqual(self.e.decide(self.req("update.check", "ai-service", uid=0), 0).verdict, Verdict.DENY)

    def test_ai_state_change_requires_user_approval_and_cannot_self_approve(self):
        d1 = self.e.decide(self.req("profile.set", "ai-service", params={"profile": "silent"}), 0)
        self.assertEqual(d1.verdict, Verdict.NEEDS_CONFIRMATION)
        self.assertIn("silent", d1.preview)
        # AI replays the token without a human approving it:
        d2 = self.e.decide(self.req("profile.set", "ai-service", params={"profile": "silent"}, tok=d1.confirmation_token), 1)
        self.assertEqual(d2.verdict, Verdict.DENY)

    def test_ai_confirmation_flow_with_human_approval(self):
        p = {"profile": "silent"}
        d1 = self.e.decide(self.req("profile.set", "ai-service", params=p), 0)
        self.assertTrue(self.e.approve(d1.confirmation_token, 1000, now=1))
        d2 = self.e.decide(self.req("profile.set", "ai-service", params=p, tok=d1.confirmation_token), 2)
        self.assertEqual(d2.verdict, Verdict.ALLOW)
        d3 = self.e.decide(self.req("profile.set", "ai-service", params=p, tok=d1.confirmation_token), 3)
        self.assertEqual(d3.verdict, Verdict.DENY)  # single use

    def test_approved_token_bound_to_exact_params_and_user(self):
        d1 = self.e.decide(self.req("profile.set", "ai-service", params={"profile": "silent"}), 0)
        self.assertFalse(self.e.approve(d1.confirmation_token, 4242, now=1))   # wrong user
        self.assertTrue(self.e.approve(d1.confirmation_token, 1000, now=1))
        d = self.e.decide(self.req("profile.set", "ai-service", params={"profile": "gaming"}, tok=d1.confirmation_token), 2)
        self.assertEqual(d.verdict, Verdict.DENY)

    def test_expired_confirmation_denied(self):
        p = {"profile": "silent"}
        d1 = self.e.decide(self.req("profile.set", "ai-service", params=p), 0)
        self.e.approve(d1.confirmation_token, 1000, now=1)
        late = self.reg.confirmation_ttl_seconds + 5
        self.assertEqual(self.e.decide(self.req("profile.set", "ai-service", params=p, tok=d1.confirmation_token), late).verdict, Verdict.DENY)
        self.assertFalse(self.e.approve(d1.confirmation_token, 1000, now=late))

    def test_forged_token_denied(self):
        d = self.e.decide(self.req("profile.set", "ai-service", params={"profile": "silent"}, tok="f" * 32), 0)
        self.assertEqual(d.verdict, Verdict.DENY)

    def test_every_decision_is_audited_and_chain_valid(self):
        self.e.decide(self.req("update.apply"), 0)
        self.e.decide(self.req("bash"), 1)
        ok, n = AuditLog.verify(self.log)
        self.assertTrue(ok)
        self.assertEqual(n, 2)

    def test_shipped_policy_has_no_ai_admin_ops(self):
        for op in self.reg.operations.values():
            self.assertFalse(op.ai_callable and op.requires_admin, op.id)

if __name__ == "__main__":
    unittest.main()

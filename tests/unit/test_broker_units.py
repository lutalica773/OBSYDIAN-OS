import tempfile
import unittest
from pathlib import Path

from obsydian_broker import AdminSessions, AuditLog, Registry
from obsydian_broker.registry import ParamError, RegistryError

POLICY = Path(__file__).resolve().parents[2] / "services/privileged-broker/policy/operations.toml"

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.r = Registry.from_toml(POLICY)

    def test_loads_expected_operations(self):
        self.assertIn("update.apply", self.r.operations)
        self.assertTrue(self.r.operations["update.apply"].requires_admin)

    def test_unknown_operation_is_none(self):
        self.assertIsNone(self.r.get("rm.rf"))
        self.assertIsNone(self.r.get(None))

    def test_enum_param_validation(self):
        op = self.r.get("profile.set")
        self.assertEqual(op.validate_params({"profile": "gaming"}), {"profile": "gaming"})
        for bad in ({"profile": "turbo"}, {"profile": "gaming; reboot"}, {}, {"profile": 1},
                    {"profile": "gaming", "extra": "x"}, "gaming"):
            with self.assertRaises(ParamError):
                op.validate_params(bad)

    def test_preview_describes_change(self):
        op = self.r.get("driver.install")
        self.assertIn("nvidia-proprietary", op.preview({"package": "nvidia-proprietary"}))

    def test_policy_rejects_ai_callable_admin_op(self):
        bad = Path(tempfile.mkdtemp()) / "p.toml"
        bad.write_text('[operations."a.b"]\ndescription="x"\nrequires_admin=true\nai_callable=true\n')
        with self.assertRaises(RegistryError):
            Registry.from_toml(bad)

    def test_policy_rejects_bad_operation_id(self):
        bad = Path(tempfile.mkdtemp()) / "p.toml"
        bad.write_text('[operations."x; rm"]\ndescription="x"\nrequires_admin=false\n')
        with self.assertRaises(RegistryError):
            Registry.from_toml(bad)

class SessionTests(unittest.TestCase):
    def test_expires_automatically(self):
        s = AdminSessions(900)
        s.start(1000, now=100, ttl=60)
        self.assertTrue(s.is_active(1000, 159.9))
        self.assertFalse(s.is_active(1000, 160))
        self.assertFalse(s.is_active(1000, 100))  # already removed

    def test_ttl_capped(self):
        s = AdminSessions(900)
        self.assertEqual(s.start(1, 0, ttl=10**9), 900)

    def test_bad_ttl(self):
        with self.assertRaises(ValueError):
            AdminSessions().start(1, 0, ttl=0)

    def test_sessions_are_per_uid(self):
        s = AdminSessions()
        s.start(1000, 0)
        self.assertFalse(s.is_active(1001, 1))

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.p = Path(tempfile.mkdtemp()) / "audit.log"

    def test_chain_verifies_and_resumes(self):
        a = AuditLog(self.p)
        a.append({"x": 1}); a.append({"x": 2})
        self.assertEqual(AuditLog.verify(self.p), (True, 2))
        AuditLog(self.p).append({"x": 3})
        self.assertEqual(AuditLog.verify(self.p), (True, 3))

    def test_modification_detected(self):
        a = AuditLog(self.p)
        for i in range(3):
            a.append({"i": i})
        self.p.write_text(self.p.read_text().replace('"i": 1', '"i": 9'))
        self.assertFalse(AuditLog.verify(self.p)[0])

    def test_deleted_middle_record_detected(self):
        a = AuditLog(self.p)
        for i in range(3):
            a.append({"i": i})
        lines = self.p.read_text().splitlines()
        self.p.write_text("\n".join([lines[0], lines[2]]) + "\n")
        self.assertFalse(AuditLog.verify(self.p)[0])

    def test_refuses_to_append_to_corrupt_log(self):
        self.p.write_text("garbage\n")
        with self.assertRaises(ValueError):
            AuditLog(self.p)

if __name__ == "__main__":
    unittest.main()

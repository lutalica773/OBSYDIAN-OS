import unittest
import render_bib_config as bib

KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAM ci@test"

class CiAdminTests(unittest.TestCase):
    def test_default_has_single_unprivileged_user(self):
        out = bib.render(KEY, False)
        self.assertEqual(out.count("[[customizations.user]]"), 1)
        self.assertNotIn("citest", out)

    def test_ci_admin_adds_separate_wheel_user_and_keeps_standard_user(self):
        out = bib.render(KEY, False, ci_admin=True)
        self.assertEqual(out.count("[[customizations.user]]"), 2)
        self.assertIn('groups = []', out)                 # obsydian still has no groups
        self.assertIn('name = "citest"', out)

if __name__ == "__main__":
    unittest.main()

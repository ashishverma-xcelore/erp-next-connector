"""Guards for what Frappe's Marketplace audit and the connect flow depend on."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "exei_connector"


class MarketplaceAuditTests(unittest.TestCase):
    def test_every_manual_commit_says_why(self):
        for path in PKG.rglob("*.py"):
            lines = path.read_text().splitlines()
            for n, line in enumerate(lines):
                if "frappe.db.commit()" in line:
                    self.assertIn("# nosemgrep: frappe-manual-commit", line, f"{path.name}:{n + 1}")

    def test_no_set_user(self):
        for path in PKG.rglob("*.py"):
            self.assertNotIn("frappe.set_user(", path.read_text(), path.name)

    def test_readme_has_no_install_commands(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIsNone(re.search(r"bench\s+get-app|bench\s+--site\s+\S+\s+install-app", readme))

    def test_new_keys_are_committed_before_exei_is_asked_to_use_them(self):
        src = (PKG / "pairing.py").read_text()
        for name in ("register", "pair"):
            body = src[src.index(f"def {name}("):]
            keys = body.index("generate_api_keys(user)")
            self.assertLess(keys, body.index("_commit_new_keys()"), name)
            self.assertLess(body.index("_commit_new_keys()"), body.index("requests.post("), name)


if __name__ == "__main__":
    unittest.main()

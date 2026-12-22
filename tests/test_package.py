"""Marketplace-readiness checks that need no Frappe: python -m unittest discover -s tests"""
import ast
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "exei_connector"


def hook_values():
    values = {}
    for node in ast.parse((PKG / "hooks.py").read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass  # computed at import time (doc_events etc.)
    return values


class PackageTests(unittest.TestCase):
    def test_short_description_fits_marketplace(self):
        desc = hook_values()["app_description"]
        self.assertGreaterEqual(len(desc), 40)
        self.assertLessEqual(len(desc), 80)

    def test_logo_file_exists(self):
        logo = hook_values()["app_logo_url"]
        rel = logo.replace("/assets/exei_connector/", "")
        self.assertTrue((PKG / "public" / rel).is_file())

    def test_license_is_mit(self):
        self.assertEqual(hook_values()["app_license"], "mit")
        self.assertIn("MIT License", (ROOT / "license.txt").read_text())

    def test_tracked_doctypes_are_readable_by_the_integration_role(self):
        src = (PKG / "install.py").read_text()
        block = re.search(r"READ_DOCTYPES = \[(.*?)\]", src, re.S).group(1)
        readable = set(re.findall(r'"([^"]+)"', block))
        tracked = set(ast.literal_eval(
            re.search(r"TRACKED_DOCTYPES = (\{.*?\n\})", (PKG / "hooks.py").read_text(), re.S)
            .group(1).replace("_MASTER", "[]").replace("_SUBMITTABLE", "[]")
        ))
        self.assertEqual(tracked - readable, set())

    def test_every_module_has_a_version(self):
        self.assertRegex((PKG / "__init__.py").read_text(), r'__version__ = "\d+\.\d+\.\d+"')

    def test_changelog_mentions_current_version(self):
        version = re.search(r'"(\d+\.\d+\.\d+)"', (PKG / "__init__.py").read_text()).group(1)
        self.assertIn(f"## {version}", (ROOT / "CHANGELOG.md").read_text())


if __name__ == "__main__":
    unittest.main()

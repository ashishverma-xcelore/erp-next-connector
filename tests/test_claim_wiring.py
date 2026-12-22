"""Static guards for the claim flow. The Frappe-bound code itself is exercised on a real site; these catch wiring that drifts."""
import ast
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "exei_connector"
SETTINGS = PKG / "exei_connector" / "doctype" / "exei_settings"


def doctype():
    return json.loads((SETTINGS / "exei_settings.json").read_text())


class ClaimWiringTests(unittest.TestCase):
    def test_scheduler_checks_the_claim_every_minute(self):
        src = (PKG / "hooks.py").read_text()
        cron = re.search(r'"\* \* \* \* \*": \[(.*?)\]', src, re.S).group(1)
        self.assertIn("exei_connector.pairing.check_claim", cron)
        self.assertIn("exei_connector.events.flush_outbox", cron)

    def test_every_field_the_code_sets_exists_on_the_settings_doctype(self):
        fields = {f["fieldname"] for f in doctype()["fields"]}
        used = set()
        for name in ("pairing.py", "api.py", "install.py"):
            used |= set(re.findall(r"settings\.([a-z_]+)\s*=", (PKG / name).read_text()))
        self.assertEqual(used - fields, set())

    def test_field_order_lists_every_field_once(self):
        d = doctype()
        order = d["field_order"]
        self.assertEqual(len(order), len(set(order)))
        self.assertEqual(set(order), {f["fieldname"] for f in d["fields"]})

    def test_the_statuses_the_code_uses_are_allowed(self):
        options = next(f for f in doctype()["fields"] if f["fieldname"] == "status")["options"].split("\n")
        used = set()
        for name in ("pairing.py", "api.py", "install.py", "events.py"):
            used |= set(re.findall(r'status = "([^"]+)"', (PKG / name).read_text()))
        self.assertEqual(used - set(options), set())

    def test_disconnect_does_not_ask_for_a_new_registration(self):
        src = (PKG / "api.py").read_text()
        body = src[src.index("def disconnect"):]
        self.assertIn("retry_registration = 0", body)

    def test_registration_sends_a_contact_and_understands_an_immediate_connection(self):
        src = (PKG / "pairing.py").read_text()
        self.assertIn('"ownerEmail": installer_email()', src)
        self.assertIn('data.get("status") == "connected"', src)

    def test_install_registers_only_when_no_pairing_code_was_given(self):
        tree = ast.parse((PKG / "install.py").read_text())
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_try_auto_connect")
        src = ast.unparse(fn)
        self.assertLess(src.index("auto_connect_from_site_config"), src.index("register"))


if __name__ == "__main__":
    unittest.main()

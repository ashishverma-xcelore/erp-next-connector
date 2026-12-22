"""Pure tests (no Frappe needed): python -m unittest discover -s tests"""
import base64
import hashlib
import hmac
import json
import unittest

from exei_connector.signing import (
    build_body,
    event_name,
    is_permanent_failure,
    retry_delay_seconds,
    sign,
)


class SigningTest(unittest.TestCase):
    def test_body_is_the_thin_event_the_service_expects(self):
        body = build_body("Sales Order", "SAL-ORD-2026-00042", "2026-12-17 10:42:08.511204", 1, "on_submit")
        self.assertEqual(
            json.loads(body),
            {
                "doctype": "Sales Order",
                "name": "SAL-ORD-2026-00042",
                "modified": "2026-12-17 10:42:08.511204",
                "docstatus": 1,
                "event": "on_submit",
            },
        )

    def test_signature_is_base64_hmac_sha256_of_the_exact_bytes(self):
        body = build_body("Item", "EXEI-FTW-001", "2026-12-17 10:00:00", 0, "on_update")
        expected = base64.b64encode(hmac.new(b"secret-123", body, hashlib.sha256).digest()).decode()
        self.assertEqual(sign(body, "secret-123"), expected)
        self.assertNotEqual(sign(body + b" ", "secret-123"), expected)

    def test_event_names_match_what_the_service_accepts(self):
        self.assertEqual(event_name("on_update_after_submit"), "on_change")
        for ev in ("on_update", "on_submit", "on_cancel", "on_change", "on_trash"):
            self.assertEqual(event_name(ev), ev)

    def test_retry_backoff_grows_and_caps_at_one_hour(self):
        self.assertEqual([retry_delay_seconds(n) for n in (1, 2, 3, 4)], [60, 120, 240, 480])
        self.assertEqual(retry_delay_seconds(30), 3600)

    def test_only_real_client_errors_are_permanent(self):
        self.assertTrue(is_permanent_failure(400))
        self.assertTrue(is_permanent_failure(401))
        for transient in (408, 425, 429, 500, 502, 503):
            self.assertFalse(is_permanent_failure(transient))


if __name__ == "__main__":
    unittest.main()

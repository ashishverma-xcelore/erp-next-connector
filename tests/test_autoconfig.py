import unittest

from exei_connector.autoconfig import (
    InvalidPairingConfig,
    normalize_code,
    normalize_since,
    normalize_url,
    pairing_request_from,
)


class AutoconfigTests(unittest.TestCase):
    def test_nothing_configured_means_no_request(self):
        self.assertIsNone(pairing_request_from({}))
        self.assertIsNone(pairing_request_from({"exei_url": "https://api.exei.ai"}))
        self.assertIsNone(pairing_request_from({"exei_pairing_code": ""}))
        self.assertIsNone(pairing_request_from(None))

    def test_code_alone_uses_the_default_url(self):
        self.assertEqual(pairing_request_from({"exei_pairing_code": "exei-7k2m-9qxd"}), ("EXEI-7K2M-9QXD", "https://api.exei.ai", None))

    def test_all_three_settings(self):
        conf = {"exei_pairing_code": " EXEI-AAAA-1111 ", "exei_url": "https://exei.example.com/", "exei_import_since": "2024-01-31"}
        self.assertEqual(pairing_request_from(conf), ("EXEI-AAAA-1111", "https://exei.example.com", "2024-01-31"))

    def test_bad_codes_are_refused_with_a_message(self):
        for bad in ("7K2M-9QXD", "EXEI-7K2M", "EXEI-7K2M-9QXD-1", "EXEI-7K2!-9QXD", "hello"):
            with self.assertRaises(InvalidPairingConfig, msg=bad):
                normalize_code(bad)

    def test_url_rules(self):
        self.assertEqual(normalize_url("http://localhost:3100/"), "http://localhost:3100")
        self.assertEqual(normalize_url("http://127.0.0.1:3100"), "http://127.0.0.1:3100")
        for bad in ("http://exei.example.com", "ftp://x.y", "not a url", "https://"):
            with self.assertRaises(InvalidPairingConfig, msg=bad):
                normalize_url(bad)

    def test_date_rules(self):
        self.assertIsNone(normalize_since(None))
        self.assertIsNone(normalize_since(""))
        self.assertEqual(normalize_since("2024-02-29"), "2024-02-29")
        for bad in ("2024-13-01", "31/01/2024", "yesterday"):
            with self.assertRaises(InvalidPairingConfig, msg=bad):
                normalize_since(bad)

    def test_a_malformed_setting_raises_instead_of_being_ignored(self):
        with self.assertRaises(InvalidPairingConfig):
            pairing_request_from({"exei_pairing_code": "nope"})
        with self.assertRaises(InvalidPairingConfig):
            pairing_request_from({"exei_pairing_code": "EXEI-AAAA-1111", "exei_url": "http://evil.example.com"})


if __name__ == "__main__":
    unittest.main()

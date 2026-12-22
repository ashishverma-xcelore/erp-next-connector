import unittest

from exei_connector.naming import integration_email_for


class IntegrationEmailTests(unittest.TestCase):
    def test_a_site_name_with_a_dot_is_used_exactly_as_before(self):
        # Users created by earlier versions must keep matching, so these must not change.
        self.assertEqual(integration_email_for("xcelore.m.frappe.cloud"), "exei-integration@xcelore.m.frappe.cloud")
        self.assertEqual(integration_email_for("mysite.local"), "exei-integration@mysite.local")
        self.assertEqual(integration_email_for("Shop.Example.COM"), "exei-integration@Shop.Example.COM")

    def test_a_dotless_site_name_gets_a_domain_ERPNext_accepts(self):
        # "frontend" is the site name in the frappe_docker demo. ERPNext refuses an email domain with no dot.
        self.assertEqual(integration_email_for("frontend"), "exei-integration@frontend.local")
        self.assertEqual(integration_email_for("localhost"), "exei-integration@localhost.local")

    def test_a_port_is_dropped(self):
        self.assertEqual(integration_email_for("localhost:8000"), "exei-integration@localhost.local")
        self.assertEqual(integration_email_for("mysite.local:8000"), "exei-integration@mysite.local")

    def test_characters_an_email_domain_cannot_have_are_replaced_only_for_dotless_names(self):
        self.assertEqual(integration_email_for("My_Site 1"), "exei-integration@my-site-1.local")

    def test_an_empty_name_still_gives_a_valid_address(self):
        self.assertEqual(integration_email_for(""), "exei-integration@site.local")
        self.assertEqual(integration_email_for(None), "exei-integration@site.local")

    def test_every_result_has_a_dot_in_the_domain(self):
        for name in ("frontend", "localhost", "a", "x_y", "", "site:1", "a.b"):
            self.assertIn(".", integration_email_for(name).split("@")[1], name)


if __name__ == "__main__":
    unittest.main()

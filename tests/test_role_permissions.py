import pathlib
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


class RolePermissionTests(unittest.TestCase):
    def test_the_role_cannot_export(self):
        """Frappe turns export on by default; docs/data-and-permissions.md promises it is off."""
        frappe = mock.MagicMock()
        permissions = mock.MagicMock()
        fields = types.SimpleNamespace(create_custom_fields=mock.MagicMock())
        stubs = {
            "frappe": frappe,
            "frappe.permissions": permissions,
            "frappe.custom": mock.MagicMock(),
            "frappe.custom.doctype": mock.MagicMock(),
            "frappe.custom.doctype.custom_field": mock.MagicMock(),
            "frappe.custom.doctype.custom_field.custom_field": fields,
        }
        with mock.patch.dict(sys.modules, stubs):
            sys.modules.pop("exei_connector.install", None)
            from exei_connector import install

            install.ensure_role_and_permissions()
            sys.modules.pop("exei_connector.install", None)

        switched_off = {c.args for c in permissions.update_permission_property.call_args_list}
        self.assertEqual(switched_off, {(d, install.ROLE, 0, "export", 0) for d in install.READ_DOCTYPES})

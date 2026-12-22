"""Everything the store owner used to do by hand happens here, when the app is installed."""
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

ROLE = "Exei Read"

# Read-only access, nothing more: what Exei needs to answer shoppers and owners.
READ_DOCTYPES = [
    "Company", "Currency", "UOM", "Warehouse", "Item", "Item Group", "Brand", "Item Price", "Price List", "Bin",
    "Customer", "Customer Group", "Territory", "Supplier", "Supplier Group",
    "Quotation", "Sales Order", "Sales Invoice", "Delivery Note", "Payment Entry",
    "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Deleted Document",
]

CUSTOM_FIELDS = {
    "Sales Order": [
        {
            "fieldname": "exei_checkout_id",
            "label": "Exei Checkout ID",
            "fieldtype": "Data",
            "insert_after": "po_no",
            "allow_on_submit": 1,
            "no_copy": 1,
            "search_index": 1,
            "description": "Set by the store website; links this order to an Exei checkout session",
        }
    ],
}


SUPPORTED_MAJORS = (15, 16)


def before_install():
    """Stop early, with a clear message, on a Frappe version this app was not built for."""
    major = int(str(frappe.__version__).split(".")[0])
    if major not in SUPPORTED_MAJORS:
        frappe.throw(
            f"Exei Connector supports Frappe/ERPNext v15 and v16. This site runs Frappe v{major}.",
            title="Unsupported version",
        )


def after_install():
    ensure_role_and_permissions()
    create_custom_fields(CUSTOM_FIELDS, update=True)
    settings = frappe.get_single("Exei Settings")
    if not settings.status:
        settings.status = "Not connected"
    settings.save(ignore_permissions=True)
    frappe.db.commit()
    print("Exei Connector installed. Open Exei Settings and click “Connect Exei”.")


def after_migrate():
    # Keeps permissions and fields in place after ERPNext upgrades.
    ensure_role_and_permissions()
    create_custom_fields(CUSTOM_FIELDS, update=True)


def ensure_role_and_permissions():
    if not frappe.db.exists("Role", ROLE):
        frappe.get_doc({"doctype": "Role", "role_name": ROLE, "desk_access": 1}).insert(ignore_permissions=True)
    from frappe.permissions import add_permission

    for doctype in READ_DOCTYPES:
        if frappe.db.exists("DocType", doctype):
            add_permission(doctype, ROLE, 0)  # read only, at permission level 0


def integration_user_email():
    host = (frappe.local.site or "site").split(":")[0]
    return f"exei-integration@{host}"


def ensure_integration_user():
    """API-only user with the Exei Read role. It has no password, so nobody can log in as it."""
    email = integration_user_email()
    if frappe.db.exists("User", email):
        user = frappe.get_doc("User", email)
        user.enabled = 1
        if ROLE not in [r.role for r in user.roles]:
            user.append("roles", {"role": ROLE})
        user.save(ignore_permissions=True)
        return user
    user = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": "Exei Integration",
            "user_type": "System User",
            "send_welcome_email": 0,
            "enabled": 1,
            "roles": [{"role": ROLE}],
        }
    )
    user.flags.ignore_password_policy = True
    user.insert(ignore_permissions=True)
    return user


def generate_api_keys(user):
    """Same as User → Settings → API Access → Generate Keys. A new secret replaces the old one at once."""
    api_secret = frappe.generate_hash(length=15)
    if not user.api_key:
        user.api_key = frappe.generate_hash(length=15)
    user.api_secret = api_secret
    user.save(ignore_permissions=True)
    return user.api_key, api_secret


def before_uninstall():
    from exei_connector.api import notify_disconnect

    notify_disconnect(reason="uninstall")
    email = integration_user_email()
    if frappe.db.exists("User", email):
        user = frappe.get_doc("User", email)
        user.enabled = 0  # a disabled user cannot authenticate, with any key
        user.api_key = None
        user.api_secret = frappe.generate_hash(length=15)  # empty would keep the stored secret
        user.save(ignore_permissions=True)
    frappe.db.delete("Custom DocPerm", {"role": ROLE})
    if frappe.db.exists("Role", ROLE):
        frappe.delete_doc("Role", ROLE, ignore_permissions=True, force=True)
    # The Sales Order field exei_checkout_id is kept on purpose: it holds order data.
    frappe.db.commit()

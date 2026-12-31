"""Everything the store owner used to do by hand happens here, when the app is installed."""
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from exei_connector.naming import integration_email_for

ROLE = "Exei Read"

# Read-only access, nothing more: what Exei needs to answer shoppers and owners.
READ_DOCTYPES = [
    "Company", "Currency", "UOM", "Warehouse", "Item", "Item Group", "Brand", "Item Price", "Price List", "Bin",
    "Customer", "Customer Group", "Contact", "Address", "Territory", "Supplier", "Supplier Group",
    "Quotation", "Sales Order", "Sales Invoice", "Delivery Note", "Payment Entry",
    "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Deleted Document", "Exei Wishlist",
    "Web Page", "Help Article",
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
    user = ensure_integration_user()  # the user exists from the start; its keys are made when Exei pairs
    settings = frappe.get_single("Exei Settings")
    settings.integration_user = user.name
    if not settings.status:
        settings.status = "Not connected"
    warnings = environment_warnings()
    if warnings and settings.status != "Connected":
        settings.last_error = " ".join(warnings)[:1000]
    settings.save(ignore_permissions=True)
    print("Exei Connector installed.")
    for line in warnings:
        print(f"  Warning: {line}")
    _try_auto_connect(first_install=True)


def _try_auto_connect(first_install: bool = False):
    from exei_connector.pairing import auto_connect_from_site_config

    outcome = auto_connect_from_site_config()
    if outcome:
        print(f"  {outcome}")
    elif first_install:
        # No pairing code anywhere: this is a marketplace install. Introduce the store to Exei; its owner claims it.
        from exei_connector.pairing import register

        print(f"  {register()}")


def environment_warnings():
    """Things that would stop events reaching Exei. Reported, never fatal."""
    warnings = []
    try:
        from frappe.utils.scheduler import is_scheduler_disabled

        if is_scheduler_disabled():
            warnings.append("The scheduler is disabled, so changes will not be sent. Run: bench --site <site> enable-scheduler.")
    except Exception:  # noqa: BLE001 - a missing helper on some versions must not break install
        frappe.logger("exei_connector").exception("Could not check whether the scheduler is enabled")
    if not frappe.conf.get("host_name"):
        warnings.append("host_name is not set in site config, so Exei may get a wrong site URL. Run: bench --site <site> set-config host_name https://your-site.")
    return warnings


def after_migrate():
    # Keeps permissions and fields in place after ERPNext upgrades.
    ensure_role_and_permissions()
    restrict_integration_user()
    create_custom_fields(CUSTOM_FIELDS, update=True)
    _try_auto_connect()  # covers an owner who added exei_pairing_code after install, then ran bench migrate


def ensure_role_and_permissions():
    # ! No desk access: a desk role gives the integration user Frappe's "All" and "Desk User" rights, which can write
    if not frappe.db.exists("Role", ROLE):
        frappe.get_doc({"doctype": "Role", "role_name": ROLE, "desk_access": 0}).insert(ignore_permissions=True)
    elif frappe.db.get_value("Role", ROLE, "desk_access"):
        role = frappe.get_doc("Role", ROLE)
        role.desk_access = 0
        role.save(ignore_permissions=True)
    from frappe.permissions import add_permission, update_permission_property

    for doctype in READ_DOCTYPES:
        if frappe.db.exists("DocType", doctype):
            rule = {"parent": doctype, "role": ROLE, "permlevel": 0, "if_owner": 0}
            if not frappe.db.exists("Custom DocPerm", rule):  # add_permission shows the owner a notice for a rule that exists
                add_permission(doctype, ROLE, 0)  # read only, at permission level 0
            update_permission_property(doctype, ROLE, 0, "export", 0)  # Frappe turns export on by default
    hide_deleted_contents()


def hide_deleted_contents():
    """Exei needs to know what was deleted, never what it contained: `data` holds the whole record, of any DocType."""
    from frappe.permissions import add_permission

    frappe.make_property_setter(
        {"doctype": "Deleted Document", "fieldname": "data", "property": "permlevel", "value": 1, "property_type": "Int"}
    )
    # ! the field now sits at level 1, so the people who restore deleted records need read access to that level
    rule = {"parent": "Deleted Document", "role": "System Manager", "permlevel": 1, "if_owner": 0}
    if not frappe.db.exists("Custom DocPerm", rule):
        add_permission("Deleted Document", "System Manager", 1)


def integration_user_email():
    return integration_email_for(frappe.local.site)


def ensure_integration_user():
    """API-only user with the Exei Read role. It has no password, so nobody can log in as it."""
    email = integration_user_email()
    if frappe.db.exists("User", email):
        user = frappe.get_doc("User", email)
        user.enabled = 1
        _only_our_role(user)
        return user
    user = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": "Exei Integration",
            "send_welcome_email": 0,
            "enabled": 1,
            "roles": [{"role": ROLE}],
        }
    )
    user.flags.ignore_password_policy = True
    user.insert(ignore_permissions=True)
    return user


def _only_our_role(user):
    """A role someone added to this user would otherwise reach Exei with the next key."""
    user.set("roles", [{"role": ROLE}])
    user.save(ignore_permissions=True)


def restrict_integration_user():
    """For sites installed earlier. It never re-enables a user the owner has disabled."""
    email = integration_user_email()
    if frappe.db.exists("User", email):
        _only_our_role(frappe.get_doc("User", email))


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

    email = integration_user_email()
    if frappe.db.exists("User", email):
        user = frappe.get_doc("User", email)
        user.enabled = 0  # a disabled user cannot authenticate, with any key
        user.api_key = None
        user.api_secret = frappe.generate_hash(length=15)  # empty would keep the stored secret
        user.save(ignore_permissions=True)
    notify_disconnect(reason="uninstall")  # after the key is dead, so a failure here leaves nothing usable
    frappe.db.delete("Custom DocPerm", {"role": ROLE})
    # put the deleted-record contents back where they were before this app
    frappe.db.delete("Property Setter", {"doc_type": "Deleted Document", "field_name": "data", "property": "permlevel"})
    frappe.db.delete("Custom DocPerm", {"parent": "Deleted Document", "role": "System Manager", "permlevel": 1})
    frappe.clear_cache(doctype="Deleted Document")
    if frappe.db.exists("Role", ROLE):
        frappe.delete_doc("Role", ROLE, ignore_permissions=True, force=True)
    # The Sales Order field exei_checkout_id is kept on purpose: it holds order data.

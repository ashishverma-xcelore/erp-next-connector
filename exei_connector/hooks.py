app_name = "exei_connector"
app_title = "Exei Connector"
app_publisher = "Xcelore"
app_description = "Sync ERPNext products, stock and orders to Exei AI agents"
app_logo_url = "/assets/exei_connector/images/exei-logo.svg"
app_icon = "octicon octicon-sync"
app_color = "#5B4BFF"
app_license = "mit"
required_apps = ["erpnext"]

# The apps screen entry. On Frappe 16 the dock below puts Exei on ERPNext's left menu instead.
add_to_apps_screen = [
    {
        "name": app_name,
        "logo": app_logo_url,
        "title": "Exei",
        "route": "/app/exei-settings",
        "has_permission": "exei_connector.api.has_app_permission",
    }
]

# Opens Exei once after install
app_include_js = "/assets/exei_connector/js/onboarding.js"
# The Exei mark, used by the menu entries
app_include_icons = "/assets/exei_connector/icons.svg?v=5"

# ------------------------------------------------------------------ install / uninstall
before_install = "exei_connector.install.before_install"
after_install = "exei_connector.install.after_install"
after_migrate = "exei_connector.install.after_migrate"
before_uninstall = "exei_connector.install.before_uninstall"

# ------------------------------------------------------------------ change events → outbox
# Same DocTypes the Exei sync service tracks. Each change writes an Exei Outbox row in the SAME
# database transaction as the document, so an event exists exactly when the change does.
_HANDLER = "exei_connector.events.on_doc_event"
_MASTER = ["on_update", "on_trash"]
_SUBMITTABLE = ["on_update", "on_submit", "on_cancel", "on_update_after_submit", "on_trash", "on_change"]

TRACKED_DOCTYPES = {
    "Warehouse": _MASTER,
    "Item Group": _MASTER,
    "Brand": _MASTER,
    "Item": _MASTER,
    "Item Price": _MASTER,
    "Customer": _MASTER,
    # Kept by Exei only when linked to a Customer
    "Contact": _MASTER,
    "Address": _MASTER,
    # Published policy pages and FAQs: Exei trains its AI on their links
    "Web Page": _MASTER,
    "Help Article": _MASTER,
    "Supplier": _MASTER,
    "Sales Order": _SUBMITTABLE,
    "Sales Invoice": _SUBMITTABLE,
    "Delivery Note": _SUBMITTABLE,
    "Payment Entry": _SUBMITTABLE,
    "Quotation": _SUBMITTABLE,
    "Purchase Order": _SUBMITTABLE,
    "Purchase Receipt": _SUBMITTABLE,
    "Purchase Invoice": _SUBMITTABLE,
    # A shopper's saved products, written by the store website
    "Exei Wishlist": _MASTER,
    # Stock levels: the app can see these directly (webhooks could not); sent once per Bin per run.
    "Bin": ["on_update"],
}

doc_events = {doctype: {event: _HANDLER for event in events} for doctype, events in TRACKED_DOCTYPES.items()}

# Not sent themselves: they move stock, which ERPNext writes without any Bin event.
for _doctype in ("Stock Entry", "Stock Reconciliation"):
    doc_events[_doctype] = {event: "exei_connector.events.on_stock_event" for event in ("on_submit", "on_cancel")}

# ------------------------------------------------------------------ sender
# Changes are sent right after they are committed; this cron retries whatever did not get through.
scheduler_events = {
    "cron": {"* * * * *": ["exei_connector.events.flush_outbox", "exei_connector.pairing.check_claim"]},
    "daily": ["exei_connector.events.cleanup_outbox"],
}

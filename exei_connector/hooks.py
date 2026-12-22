app_name = "exei_connector"
app_title = "Exei Connector"
app_publisher = "Xcelore"
app_description = "Sync ERPNext products, stock and orders to Exei AI agents"
app_logo_url = "/assets/exei_connector/images/exei-logo.svg"
app_icon = "octicon octicon-sync"
app_color = "#5B4BFF"
app_license = "mit"
required_apps = ["erpnext"]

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
    "Supplier": _MASTER,
    "Sales Order": _SUBMITTABLE,
    "Sales Invoice": _SUBMITTABLE,
    "Delivery Note": _SUBMITTABLE,
    "Payment Entry": _SUBMITTABLE,
    "Quotation": _SUBMITTABLE,
    "Purchase Order": _SUBMITTABLE,
    "Purchase Receipt": _SUBMITTABLE,
    "Purchase Invoice": _SUBMITTABLE,
    # Stock levels: the app can see these directly (webhooks could not); pending rows are merged per Bin.
    "Bin": ["on_update"],
}

doc_events = {doctype: {event: _HANDLER for event in events} for doctype, events in TRACKED_DOCTYPES.items()}

# ------------------------------------------------------------------ sender
scheduler_events = {
    "cron": {"* * * * *": ["exei_connector.events.flush_outbox", "exei_connector.pairing.check_claim"]},
    "daily": ["exei_connector.events.cleanup_outbox"],
}

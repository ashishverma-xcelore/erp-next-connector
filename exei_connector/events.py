"""Change events: written to Exei Outbox with the change, sent right after the commit, retried by the scheduler."""
import frappe
import requests
from frappe.utils import add_to_date, now_datetime

from exei_connector.related import POSTING_EVENTS, linked_documents, newest_per_document, stock_locations
from exei_connector.signing import build_body, event_name, is_permanent_failure, retry_delay_seconds, sign

OUTBOX = "Exei Outbox"
MAX_ATTEMPTS = 20
BATCH = 200
SEND_TIMEOUT = 10


def _settings():
    return frappe.get_cached_doc("Exei Settings")


def _is_live(settings) -> bool:
    return bool(settings.enabled and settings.status == "Connected" and settings.connection_id)


def on_doc_event(doc, method=None):
    """doc_events hook for every tracked DocType. Runs inside the document's own transaction."""
    if not _should_record():
        return
    if doc.flags.in_delete and method != "on_trash":
        return  # Frappe fires on_change after on_trash; it must not look like the document still exists
    ev = event_name(method or "on_update")
    _record(doc.doctype, doc.name, ev, str(doc.modified), doc.docstatus or 0)
    if method in POSTING_EVENTS:
        _record_related(doc)


def on_stock_event(doc, method=None):
    """Stock Entry and Stock Reconciliation are not sent themselves, only the stock levels they move."""
    if _should_record():
        _record_related(doc)


def _should_record() -> bool:
    if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_patch:
        return False
    return _is_live(_settings())


def _record_related(doc):
    items = doc.get("items") or []
    for doctype, name in linked_documents(doc.doctype, items, doc.get("references") or []):
        if doctype not in frappe.get_hooks("doc_events"):
            continue  # a reference to something Exei does not sync, such as a Journal Entry
        row = frappe.db.get_value(doctype, name, ["modified", "docstatus"], as_dict=True)
        if row:
            _record(doctype, name, "on_change", str(row.modified), row.docstatus)
    for item_code, warehouse in stock_locations(items):
        row = frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, ["name", "modified"], as_dict=True)
        if row:
            _record("Bin", row.name, "on_update", str(row.modified), 0)


def _record(doctype: str, name: str, event: str, modified: str, docstatus: int):
    # Always a new row. Editing a waiting one races with the sender, which could mark it Sent and lose the change.
    frappe.get_doc(
        {
            "doctype": OUTBOX,
            "ref_doctype": doctype,
            "ref_name": name,
            "event": event,
            "doc_modified": modified,
            "docstatus_value": docstatus,
            "status": "Pending",
            "attempts": 0,
            "next_retry": now_datetime(),
        }
    ).insert(ignore_permissions=True)
    _send_after_commit()


def _send_after_commit():
    """Queue one send for this transaction, to run once the change is committed."""
    if frappe.flags.exei_send_queued:
        return
    frappe.flags.exei_send_queued = True
    frappe.db.after_commit.add(_enqueue_send)
    frappe.db.after_rollback.add(_forget_send)


def _forget_send():
    frappe.flags.exei_send_queued = False


def _enqueue_send():
    _forget_send()
    try:
        frappe.enqueue("exei_connector.events.flush_outbox", queue="short")
    except Exception:  # noqa: BLE001 - the save is already committed; the scheduled send picks the row up
        frappe.log_error(title="Exei: could not queue an immediate send")


def flush_outbox(limit: int = BATCH) -> dict:
    """Send pending events, oldest first. Stops early if Exei is unreachable."""
    settings = _settings()
    if not _is_live(settings):
        return {"sent": 0, "skipped": "not connected"}
    secret = settings.get_password("event_secret")
    url = f"{settings.exei_url.rstrip('/')}/webhooks/erpnext/{settings.connection_id}"
    rows = frappe.get_all(
        OUTBOX,
        filters={"status": "Pending", "next_retry": ["<=", now_datetime()]},
        fields=["name", "ref_doctype", "ref_name", "event", "doc_modified", "docstatus_value", "attempts"],
        order_by="creation asc",
        limit_page_length=limit,
    )
    sent = failed = 0
    network_errors = 0
    for row, names in newest_per_document(rows):
        body = build_body(row.ref_doctype, row.ref_name, row.doc_modified, row.docstatus_value, row.event)
        try:
            resp = requests.post(
                url,
                data=body,
                headers={"Content-Type": "application/json", "X-Frappe-Webhook-Signature": sign(body, secret)},
                timeout=SEND_TIMEOUT,
            )
            status, error = resp.status_code, None if resp.ok else frappe.utils.escape_html(resp.text)[:500]
        except requests.RequestException as exc:
            status, error = 0, str(exc)[:500]
            network_errors += 1

        if status and 200 <= status < 300:
            sent_values = {"status": "Sent", "sent_at": now_datetime(), "last_error": None}
            frappe.db.set_value(OUTBOX, {"name": ["in", names]}, sent_values)
            sent += 1
            network_errors = 0
        else:
            attempts = (row.attempts or 0) + 1
            permanent = bool(status) and is_permanent_failure(status)
            frappe.db.set_value(
                OUTBOX,
                {"name": ["in", names]},
                {
                    "attempts": attempts,
                    "last_error": f"HTTP {status}: {error}" if status else error,
                    "status": "Failed" if permanent or attempts >= MAX_ATTEMPTS else "Pending",
                    "next_retry": add_to_date(now_datetime(), seconds=retry_delay_seconds(attempts)),
                },
            )
            failed += 1
            if network_errors >= 3:
                break  # Exei is down: try again next minute instead of waiting on every row
        # Recorded per row: a crash later in the batch must not send delivered events again.
        frappe.db.commit()  # nosemgrep: frappe-manual-commit

    pending = frappe.db.count(OUTBOX, {"status": "Pending"})
    frappe.db.set_single_value(
        "Exei Settings",
        {
            "last_flush_at": now_datetime(),
            "pending_events": pending,
            "last_error": None if not failed else f"{failed} event(s) not delivered in the last run",
        },
    )
    return {"sent": sent, "failed": failed, "pending": pending}


def cleanup_outbox():
    """Daily: drop delivered rows after 7 days and failed ones after 30."""
    frappe.db.delete(OUTBOX, {"status": "Sent", "creation": ["<", add_to_date(now_datetime(), days=-7)]})
    frappe.db.delete(OUTBOX, {"status": "Failed", "creation": ["<", add_to_date(now_datetime(), days=-30)]})

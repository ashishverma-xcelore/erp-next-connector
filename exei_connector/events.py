"""Change events: written to Exei Outbox with the change, sent by a scheduler job with retries."""
import frappe
import requests
from frappe.utils import add_to_date, now_datetime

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
    if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_patch:
        return
    if not _is_live(_settings()):
        return
    ev = event_name(method or "on_update")
    modified = str(doc.modified)
    pending = frappe.db.get_value(OUTBOX, {"ref_doctype": doc.doctype, "ref_name": doc.name, "status": "Pending"}, "name")
    if pending:
        # One pending row per document is enough: Exei always fetches the latest version.
        frappe.db.set_value(
            OUTBOX, pending, {"doc_modified": modified, "event": ev, "docstatus_value": doc.docstatus or 0}, update_modified=False
        )
        return
    frappe.get_doc(
        {
            "doctype": OUTBOX,
            "ref_doctype": doc.doctype,
            "ref_name": doc.name,
            "event": ev,
            "doc_modified": modified,
            "docstatus_value": doc.docstatus or 0,
            "status": "Pending",
            "attempts": 0,
            "next_retry": now_datetime(),
        }
    ).insert(ignore_permissions=True)


def flush_outbox(limit: int = BATCH) -> dict:
    """Every minute: send pending events, oldest first. Stops early if Exei is unreachable."""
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
    for row in rows:
        body = build_body(row.ref_doctype, row.ref_name, row.doc_modified, row.docstatus_value, row.event)
        try:
            resp = requests.post(
                url,
                data=body,
                headers={"Content-Type": "application/json", "X-Frappe-Webhook-Signature": sign(body, secret)},
                timeout=SEND_TIMEOUT,
            )
            status, error = resp.status_code, None if resp.ok else resp.text[:500]
        except requests.RequestException as exc:
            status, error = 0, str(exc)[:500]
            network_errors += 1

        if status and 200 <= status < 300:
            frappe.db.set_value(OUTBOX, row.name, {"status": "Sent", "sent_at": now_datetime(), "last_error": None})
            sent += 1
            network_errors = 0
        else:
            attempts = (row.attempts or 0) + 1
            permanent = bool(status) and is_permanent_failure(status)
            frappe.db.set_value(
                OUTBOX,
                row.name,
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

"""Actions behind the buttons in Exei Settings. System Manager only."""
from urllib.parse import urlparse

import frappe
import requests
from frappe import _
from frappe.utils import now_datetime

from exei_connector import __version__
from exei_connector.install import ensure_integration_user, ensure_role_and_permissions, generate_api_keys
from exei_connector.signing import sign

TIMEOUT = 30


def _check_exei_url(url: str) -> str:
    url = (url or "").strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in ("https", "http") or not parsed.netloc:
        frappe.throw(_("Exei URL must look like https://api.exei.ai"))
    if parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1"):
        frappe.throw(_("Exei URL must use https"))
    return url


def _error_message(resp) -> str:
    try:
        return resp.json().get("error", {}).get("message") or resp.text[:300]
    except ValueError:
        return resp.text[:300]


@frappe.whitelist(methods=["POST"])
def connect(pairing_code: str, exei_url: str | None = None, import_since: str | None = None):
    """Create the integration user and keys, then pair with Exei. Keys go straight to Exei and are never shown."""
    frappe.only_for("System Manager")
    settings = frappe.get_single("Exei Settings")
    exei_url = _check_exei_url(exei_url or settings.exei_url)
    code = (pairing_code or "").strip().upper()
    if not code.startswith("EXEI-"):
        frappe.throw(_("Paste the pairing code from Exei, for example EXEI-7K2M-9QXD"))

    ensure_role_and_permissions()
    user = ensure_integration_user()
    api_key, api_secret = generate_api_keys(user)
    event_secret = frappe.generate_hash(length=48)
    site_url = frappe.utils.get_url().rstrip("/")

    try:
        resp = requests.post(
            f"{exei_url}/apps/erpnext/connect",
            json={
                "pairingCode": code,
                "siteUrl": site_url,
                "siteName": frappe.local.site,
                "apiKey": api_key,
                "apiSecret": api_secret,
                "eventSecret": event_secret,
                "appVersion": __version__,
                "importSince": import_since or "2000-01-01",
            },
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        _save_error(settings, f"Could not reach Exei at {exei_url}: {exc}")
        frappe.throw(_("Could not reach Exei at {0}. Check the URL and try again.").format(exei_url))

    if not resp.ok:
        msg = _error_message(resp)
        _save_error(settings, f"Exei refused the connection ({resp.status_code}): {msg}")
        frappe.throw(_("Exei refused the connection: {0}").format(msg))

    data = resp.json()
    settings.exei_url = exei_url
    settings.connection_id = data["connectionId"]
    settings.event_secret = event_secret
    settings.integration_user = user.name
    settings.status = "Connected"
    settings.enabled = 1
    settings.connected_at = now_datetime()
    settings.last_error = None
    settings.save(ignore_permissions=True)
    frappe.db.commit()
    return {
        "connection_id": data["connectionId"],
        "erp_user": data.get("erpUser"),
        "importing": len(data.get("importing") or []),
    }


@frappe.whitelist(methods=["POST"])
def disconnect():
    frappe.only_for("System Manager")
    notify_disconnect(reason="owner")
    settings = frappe.get_single("Exei Settings")
    if settings.integration_user and frappe.db.exists("User", settings.integration_user):
        user = frappe.get_doc("User", settings.integration_user)
        # ! Frappe keeps a stored password when the field is set empty, so rotate it to a value nobody knows:
        # ! the key Exei holds stops working immediately.
        user.api_secret = frappe.generate_hash(length=15)
        user.save(ignore_permissions=True)
    settings.status = "Not connected"
    settings.enabled = 0
    settings.save(ignore_permissions=True)
    frappe.db.commit()
    return {"status": "Not connected"}


@frappe.whitelist(methods=["POST"])
def flush_now():
    frappe.only_for("System Manager")
    from exei_connector.events import flush_outbox

    return flush_outbox()


@frappe.whitelist()
def test_connection():
    frappe.only_for("System Manager")
    settings = frappe.get_single("Exei Settings")
    url = _check_exei_url(settings.exei_url)
    try:
        resp = requests.get(f"{url}/health", timeout=10)
        return {"reachable": resp.ok, "status": resp.json() if resp.ok else resp.status_code}
    except requests.RequestException as exc:
        return {"reachable": False, "error": str(exc)[:300]}


def notify_disconnect(reason: str):
    """Tell Exei to stop using this store's keys. Best effort: uninstall must not fail because Exei is down."""
    settings = frappe.get_single("Exei Settings")
    if not (settings.connection_id and settings.exei_url and settings.status == "Connected"):
        return
    body = b'{"reason":"' + reason.encode() + b'"}'
    try:
        requests.post(
            f"{settings.exei_url.rstrip('/')}/apps/erpnext/{settings.connection_id}/disconnect",
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-Frappe-Webhook-Signature": sign(body, settings.get_password("event_secret")),
            },
            timeout=10,
        )
    except requests.RequestException:
        pass


def _save_error(settings, message: str):
    settings.status = "Error"
    settings.last_error = message[:1000]
    settings.save(ignore_permissions=True)
    frappe.db.commit()

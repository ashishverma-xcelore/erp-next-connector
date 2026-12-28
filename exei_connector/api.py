"""Actions behind the buttons in Exei Settings. System Manager only."""
import frappe
import requests
from frappe import _

from exei_connector.autoconfig import InvalidPairingConfig, normalize_url
from exei_connector.pairing import pair, register
from exei_connector.signing import sign


def _check_exei_url(url: str) -> str:
    try:
        return normalize_url(url)
    except InvalidPairingConfig as exc:
        frappe.throw(_(str(exc)))


@frappe.whitelist(methods=["POST"])
def connect(pairing_code: str, exei_url: str | None = None, import_since: str | None = None):
    """Button behind Connect Exei. The work itself lives in pairing.pair, shared with install and bench."""
    frappe.only_for("System Manager")
    return pair(pairing_code, exei_url, import_since)


@frappe.whitelist(methods=["POST"])
def new_claim_link():
    """Button: ask Exei for a fresh claim link (the old one expired or was lost)."""
    frappe.only_for("System Manager")
    return {"message": register()}


@frappe.whitelist(methods=["POST"])
def take_onboarding_url():
    """The Exei setup link, handed out once so the desk does not redirect again."""
    frappe.only_for("System Manager")
    settings = frappe.get_single("Exei Settings")
    if not settings.onboarding_url or settings.onboarding_opened:
        return None
    frappe.db.set_single_value("Exei Settings", "onboarding_opened", 1)
    return settings.onboarding_url


@frappe.whitelist(methods=["POST"])
def check_claim_now():
    frappe.only_for("System Manager")
    from exei_connector.pairing import check_claim

    return check_claim()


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
    settings.claim_url = None
    settings.claim_expires_at = None
    settings.retry_registration = 0  # a disconnect is the owner's choice: do not register again by itself
    settings.save(ignore_permissions=True)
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

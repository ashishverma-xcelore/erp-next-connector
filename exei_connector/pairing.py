"""Creates the integration user and keys, then pairs this site with Exei. Used by the button, the install hook and bench."""
import frappe
import requests
from frappe import _
from frappe.utils import now_datetime

from exei_connector import __version__
from exei_connector.autoconfig import InvalidPairingConfig, normalize_code, normalize_since, normalize_url
from exei_connector.install import ensure_integration_user, ensure_role_and_permissions, generate_api_keys

TIMEOUT = 30


def _error_message(resp) -> str:
    try:
        return resp.json().get("error", {}).get("message") or resp.text[:300]
    except ValueError:
        return resp.text[:300]


def save_error(settings, message: str):
    settings.status = "Error"
    settings.last_error = message[:1000]
    settings.save(ignore_permissions=True)
    frappe.db.commit()


def pair(pairing_code: str, exei_url: str | None = None, import_since: str | None = None) -> dict:
    """Keys go straight to Exei and are never shown. Raises with a readable message on any failure."""
    settings = frappe.get_single("Exei Settings")
    try:
        code = normalize_code(pairing_code)
        url = normalize_url(exei_url or settings.exei_url)
        since = normalize_since(import_since)
    except InvalidPairingConfig as exc:
        frappe.throw(_(str(exc)))

    ensure_role_and_permissions()
    user = ensure_integration_user()
    api_key, api_secret = generate_api_keys(user)
    event_secret = frappe.generate_hash(length=48)

    try:
        resp = requests.post(
            f"{url}/apps/erpnext/connect",
            json={
                "pairingCode": code,
                "siteUrl": frappe.utils.get_url().rstrip("/"),
                "siteName": frappe.local.site,
                "apiKey": api_key,
                "apiSecret": api_secret,
                "eventSecret": event_secret,
                "appVersion": __version__,
                "importSince": since or "2000-01-01",
            },
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        save_error(settings, f"Could not reach Exei at {url}: {exc}")
        frappe.throw(_("Could not reach Exei at {0}. Check the URL and try again.").format(url))

    if not resp.ok:
        msg = _error_message(resp)
        save_error(settings, f"Exei refused the connection ({resp.status_code}): {msg}")
        frappe.throw(_("Exei refused the connection: {0}").format(msg))

    data = resp.json()
    settings.exei_url = url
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


def auto_connect_from_site_config() -> str | None:
    """Pair using exei_pairing_code from site config, if present. Never raises: install must not fail because Exei is down.

    Returns a one-line outcome for printing, or None when nothing was configured.
    """
    from frappe.installer import update_site_config

    from exei_connector.autoconfig import CODE_KEY, pairing_request_from

    settings = frappe.get_single("Exei Settings")
    if settings.status == "Connected":
        return None
    try:
        request = pairing_request_from(frappe.get_site_config())
    except InvalidPairingConfig as exc:
        save_error(settings, f"Site config: {exc}")
        return f"Exei auto-connect skipped: {exc}"
    if request is None:
        return None
    code, url, since = request
    try:
        result = pair(code, url, since)
    except Exception as exc:  # noqa: BLE001 - reported to the owner, who can retry with Connect or bench exei-connect
        return f"Exei auto-connect failed: {exc}. Use Exei Settings → Connect Exei, or: bench --site {frappe.local.site} exei-connect --code <new code>"
    update_site_config(CODE_KEY, None)  # the code is single use; do not leave it lying in site_config.json
    return f"Exei connected automatically as {result['connection_id']}."

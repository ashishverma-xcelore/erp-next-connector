"""Creates the integration user and keys, then pairs this site with Exei. Used by the button, the install hook and bench."""
import frappe
import requests
from frappe import _
from frappe.utils import now_datetime

from exei_connector import __version__
from exei_connector.autoconfig import InvalidPairingConfig, normalize_code, normalize_since, normalize_url, safe_link
from exei_connector.install import ensure_integration_user, ensure_role_and_permissions, generate_api_keys

TIMEOUT = 30


def _error_message(resp) -> str:
    try:
        message = resp.json().get("error", {}).get("message") or resp.text[:300]
    except ValueError:
        message = resp.text[:300]
    return frappe.utils.escape_html(str(message))  # ! shown in the desk


def _commit_new_keys():
    """Exei logs in with the new key while we wait for its answer. That login is a separate request, which cannot see
    anything this transaction has not committed."""
    frappe.db.commit()  # nosemgrep: frappe-manual-commit


def save_error(settings, message: str):
    settings.status = "Error"
    settings.last_error = message[:1000]
    settings.save(ignore_permissions=True)
    # Callers raise right after this, which rolls the request back. The owner must still see the error.
    frappe.db.commit()  # nosemgrep: frappe-manual-commit


def _keep_dashboard_link(settings, link) -> bool:
    """Stores the address Exei gave for this store. "Open Exei" also takes the dashboard address from it."""
    # ! The browser is sent here, so only a web address is kept
    if not safe_link(link):
        return False
    settings.onboarding_url = link
    return True


def _clear_claim(settings):
    settings.claim_url = None
    settings.claim_expires_at = None
    settings.retry_registration = 0


def _exei_url(settings) -> str:
    return normalize_url(frappe.get_site_config().get("exei_url") or settings.exei_url)


def installer_email() -> str | None:
    """Who runs this site: the first enabled System Manager with an email, never Administrator or our own API user.

    Sent to Exei only as a contact, so an Exei admin can link the store to the right account.
    """
    try:
        return _installer_email()
    except Exception:  # noqa: BLE001 - a contact is optional; never let it stop an install
        return None


def _installer_email() -> str | None:
    from exei_connector.install import integration_user_email

    rows = frappe.get_all(
        "Has Role",
        filters={"role": "System Manager", "parenttype": "User"},
        fields=["parent"],
        order_by="creation asc",
        limit_page_length=50,
    )
    skip = {"Administrator", "Guest", integration_user_email()}
    for row in rows:
        if row.parent in skip:
            continue
        enabled, email = frappe.db.get_value("User", row.parent, ["enabled", "email"]) or (0, None)
        if enabled and email and "@" in email:
            return email
    return None


def register() -> str:
    """Install from the marketplace: introduce this store to Exei with no pairing code.

    Makes the user and keys now. Exei logs in with them and, by default, connects the store at once. If Exei is set to
    wait for the owner, a claim link is kept instead. Returns a one-line outcome. Never raises: a failure is saved for
    the owner to see and retried every minute.
    """
    settings = frappe.get_single("Exei Settings")
    try:
        url = _exei_url(settings)
        ensure_role_and_permissions()
        user = ensure_integration_user()
        api_key, api_secret = generate_api_keys(user)
        event_secret = frappe.generate_hash(length=48)
        _commit_new_keys()
        resp = requests.post(
            f"{url}/apps/erpnext/register",
            json={
                "siteUrl": frappe.utils.get_url().rstrip("/"),
                "siteName": frappe.local.site,
                "apiKey": api_key,
                "apiSecret": api_secret,
                "eventSecret": event_secret,
                "appVersion": __version__,
                "ownerEmail": installer_email(),
            },
            timeout=TIMEOUT,
        )
        if not resp.ok:
            raise RuntimeError(f"Exei refused the registration ({resp.status_code}): {_error_message(resp)}")
        data = resp.json()
    except Exception as exc:  # noqa: BLE001 - install must not fail because Exei is down
        settings.retry_registration = 1  # the scheduler tries again; a fix on either side then needs no action
        save_error(settings, f"Could not register with Exei: {exc}")
        return f"Exei registration failed ({exc}). It will be retried every minute."
    settings.exei_url = url
    settings.event_secret = event_secret
    settings.integration_user = user.name
    if _keep_dashboard_link(settings, data.get("onboardingUrl")):
        settings.onboarding_opened = 0
    if data.get("status") == "connected" and data.get("connectionId"):
        settings.connection_id = data["connectionId"]
        settings.status = "Connected"
        settings.enabled = 1
        settings.connected_at = now_datetime()
        _clear_claim(settings)
        settings.last_error = None
        settings.save(ignore_permissions=True)
        return f"Connected to Exei as {data['connectionId']}."
    claim_url = safe_link(data.get("claimUrl"))
    if not claim_url:
        settings.retry_registration = 1
        save_error(settings, "Exei sent a claim link that is not a secure web address.")
        return "Exei registration failed. It will be retried every minute."
    settings.status = "Waiting for owner"
    settings.enabled = 0  # no events are recorded until the owner claims
    settings.claim_url = claim_url
    settings.claim_expires_at = frappe.utils.get_datetime(data["expiresAt"]).replace(tzinfo=None)
    settings.retry_registration = 0
    settings.last_error = None
    settings.save(ignore_permissions=True)
    # ! Whoever opens the claim link gets this store, so it is never printed or logged
    return "Open Exei Settings to finish connecting this store."


def check_claim() -> dict:
    """Every minute. Waiting: has the owner claimed? Lost or expired: register again. Registration failed: retry."""
    settings = frappe.get_single("Exei Settings")
    user = settings.integration_user
    if user and frappe.db.exists("User", user) and not frappe.db.get_value("User", user, "enabled"):
        return {"skipped": "The integration user is disabled"}  # ! the owner cut access; do not switch it back on
    if settings.retry_registration and settings.status in ("Error", "Not connected"):
        return {"registered": register()}
    if settings.status != "Waiting for owner" or not settings.claim_url:
        return {"skipped": settings.status}
    try:
        url = _exei_url(settings)
        token = settings.claim_url.rstrip("/").rsplit("/", 1)[-1]
        resp = requests.get(f"{url}/apps/erpnext/claims/{token}", timeout=10)
    except Exception:  # noqa: BLE001 - Exei unreachable: ask again next minute
        return {"waiting": True}
    if resp.status_code == 404:
        return {"registered": register()}  # Exei does not know this link (it was replaced or cleaned up)
    if not resp.ok:
        return {"waiting": True}
    data = resp.json()
    if data.get("status") == "claimed" and data.get("connectionId"):
        settings.connection_id = data["connectionId"]
        settings.status = "Connected"
        settings.enabled = 1
        settings.connected_at = now_datetime()
        settings.last_error = None
        _clear_claim(settings)
        settings.onboarding_url = None  # the owner has been to Exei already
        settings.save(ignore_permissions=True)
        return {"claimed": data["connectionId"]}
    if data.get("status") == "expired":
        return {"registered": register()}
    return {"waiting": True}


def pair(pairing_code: str, exei_url: str | None = None, import_since: str | None = None) -> dict:
    """Keys go straight to Exei and are never shown. Raises with a readable message on any failure."""
    settings = frappe.get_single("Exei Settings")
    try:
        code = normalize_code(pairing_code)
        url = normalize_url(exei_url) if exei_url else _exei_url(settings)
        since = normalize_since(import_since)
    except InvalidPairingConfig as exc:
        frappe.throw(_(str(exc)))

    ensure_role_and_permissions()
    user = ensure_integration_user()
    api_key, api_secret = generate_api_keys(user)
    event_secret = frappe.generate_hash(length=48)
    _commit_new_keys()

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
    # The owner came from the dashboard with a code, so nothing opens by itself
    if _keep_dashboard_link(settings, data.get("onboardingUrl")):
        settings.onboarding_opened = 1
    settings.integration_user = user.name
    settings.status = "Connected"
    settings.enabled = 1
    settings.connected_at = now_datetime()
    settings.last_error = None
    _clear_claim(settings)
    settings.save(ignore_permissions=True)
    # bench exei-connect has no request or job around it to commit for us, and Exei already holds this connection.
    frappe.db.commit()  # nosemgrep: frappe-manual-commit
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

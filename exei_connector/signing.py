"""Pure helpers shared by events.py and api.py. No Frappe import, so they are unit-tested on their own."""
import base64
import hashlib
import hmac
import json

# The service accepts these event names; Frappe's "after submit" edits are status-like changes.
_EVENT_ALIASES = {"on_update_after_submit": "on_change"}


def event_name(method: str) -> str:
    return _EVENT_ALIASES.get(method, method)


def build_body(doctype: str, name: str, modified: str, docstatus: int, event: str) -> bytes:
    """The same thin body a Frappe Webhook sends: Exei fetches the full document itself."""
    payload = {
        "doctype": doctype,
        "name": name,
        "modified": modified,
        "docstatus": int(docstatus or 0),
        "event": event,
    }
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign(body: bytes, secret: str) -> str:
    """base64(HMAC-SHA256(secret, body)): what Frappe puts in X-Frappe-Webhook-Signature."""
    return base64.b64encode(hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()).decode("ascii")


def retry_delay_seconds(attempts: int) -> int:
    """1 min, 2, 4, 8 … capped at 1 hour."""
    return min(60 * 2 ** max(attempts - 1, 0), 3600)


def is_permanent_failure(status_code: int) -> bool:
    """A 4xx means the event itself was refused; retrying it will not help (except timeouts / rate limits)."""
    return 400 <= status_code < 500 and status_code not in (408, 425, 429)

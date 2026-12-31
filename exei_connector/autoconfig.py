"""Reads the pairing request an owner left in site config. Pure helpers, no Frappe import, so they are unit-tested on their own."""
import re
from datetime import date
from urllib.parse import urlparse, urlsplit

DEFAULT_EXEI_URL = "https://api.exei.ai"
CODE_KEY = "exei_pairing_code"
# ! Set to the address of the production Exei dashboard before a release. A test site uses `exei_app_url` instead.
DEFAULT_EXEI_APP_URL = ""
URL_KEY = "exei_url"
SINCE_KEY = "exei_import_since"

_CODE = re.compile(r"^EXEI-[A-Z0-9]{4}-[A-Z0-9]{4}$")


class InvalidPairingConfig(ValueError):
    """The owner set something, but it cannot work. The message says what to fix."""


def normalize_code(code) -> str:
    code = str(code or "").strip().upper()
    if not _CODE.match(code):
        raise InvalidPairingConfig("The pairing code must look like EXEI-7K2M-9QXD")
    return code


def safe_link(link) -> str | None:
    """A link from Exei that is safe to put in a page and open: https, or http on this machine."""
    text = str(link or "")
    if not text or any(c in text for c in " \"'<>`\\") or not text.isprintable():
        return None
    parts = urlsplit(text)
    local = parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1")
    return text if (parts.scheme == "https" and parts.hostname) or local else None


def normalize_url(url) -> str:
    url = str(url or "").strip().rstrip("/") or DEFAULT_EXEI_URL
    parsed = urlparse(url)
    if parsed.scheme not in ("https", "http") or not parsed.netloc:
        raise InvalidPairingConfig("Exei URL must look like https://api.exei.ai")
    if parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1"):
        raise InvalidPairingConfig("Exei URL must use https")
    return url


def normalize_since(since):
    if not since:
        return None
    text = str(since).strip()
    try:
        date.fromisoformat(text)
    except ValueError:
        raise InvalidPairingConfig("Import date must look like 2024-01-31") from None
    return text


def pairing_request_from(conf: dict):
    """(code, url, import_since) when the owner left a pairing code in site config, else None. Raises if it is malformed."""
    if not (conf or {}).get(CODE_KEY):
        return None
    return (
        normalize_code(conf.get(CODE_KEY)),
        normalize_url(conf.get(URL_KEY)),
        normalize_since(conf.get(SINCE_KEY)),
    )

"""Names the app creates inside ERPNext. Pure helpers, no Frappe import, so they are unit-tested on their own."""
import re

_UNSAFE = re.compile(r"[^a-z0-9.-]+")


def integration_email_for(site: str) -> str:
    """The email of the API-only user the app creates: exei-integration@<site>.

    ERPNext rejects an email whose domain has no dot, so a site called "frontend" (the Docker demo) or "localhost" cannot
    own "exei-integration@frontend". For those, ".local" is added. A site name that already has a dot (every Frappe Cloud
    site, and "mysite.local") is used exactly as before, so users created by earlier versions keep matching.
    """
    host = (site or "site").split(":")[0].strip() or "site"
    if "." in host:
        return f"exei-integration@{host}"
    safe = _UNSAFE.sub("-", host.lower()).strip("-") or "site"
    return f"exei-integration@{safe}.local"

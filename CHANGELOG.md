# Changelog

## 0.3.0

- Marketplace install with no manual steps: on install the app creates its API user and keys, registers with Exei, and shows the owner a claim link in Exei Settings. The owner opens it once, signed in to Exei, and the store is connected. Nothing is sent or imported before that.
- New status "Waiting for owner", with Check now and Get a new link buttons. A lost or expired link is replaced automatically.
- If Exei cannot be reached at install, the install still succeeds and registration is retried every minute.
- Disconnect is the owner's choice and is never undone by itself.

## 0.2.0

- Automatic setup at install: the integration user is created immediately, and if `exei_pairing_code` (and optionally `exei_url`, `exei_import_since`) is in site config, the app generates the API key and secret and pairs with Exei with no clicks. The code is removed from site config once used.
- New command `bench --site <site> exei-connect --code EXEI-XXXX-XXXX` to pair or retry without the UI.
- Install and migrate now warn (never fail) when the scheduler is disabled or `host_name` is not set.
- Connect logic moved to one shared function used by the button, install and bench.
- Fix: the integration user's email is valid on sites without a dot in the name (for example `frontend`).

## 0.1.0

- First release.
- One-click connect with a pairing code; the app creates its own read-only user and API key.
- Signed change events for 16 DocTypes, with a transactional outbox and automatic retries.
- Exei Settings page (connect, disconnect, test, send now) and Exei Outbox list.
- Clean disconnect and uninstall.
- Install is refused on Frappe versions other than v15 and v16.

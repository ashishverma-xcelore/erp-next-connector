# Changelog

## Unreleased

- Published Web Pages and Help Articles, such as policies and FAQs, are sent to Exei's AI by their links. Run `bench migrate`.
- Buyer contacts and addresses are sent to Exei: email, phone and postal address. Exei keeps only those linked to a Customer. Run `bench migrate` to give the Exei Read role access.
- New Exei Wishlist record: products a shopper saved on the store website are sent to Exei.
- The menu shows the Exei logo, with Open Exei, Exei Settings and Sync Log entries.
- After install, Exei opens in a new tab. When the browser blocks it, a button opens it.
- Exei URL is no longer shown. A test site sets `exei_url` and `exei_app_url` in site config.
- Exei now has its own menu entry: on ERPNext's left menu on version 16, and on the apps screen on version 15. It opens Exei Settings.
- Fix: the Exei Read role no longer has export permission. Existing sites are corrected on `bench migrate`.

## 0.3.2

- Changes are sent to Exei right after they are saved. The scheduled job now only retries.
- Stock levels and linked document statuses moved by a submit or cancel are sent at once too.
- Fix: deleting a submitted-type document (order, invoice, quotation and so on) was not reported.
- Fix: a save made while an earlier notice was being sent could be lost.

## 0.3.1

- Fix: the new API key is committed before Exei is asked to log in with it. Without this the login check at connect or install cannot succeed.
- Frappe Marketplace audit: removed unnecessary manual commits, explained the ones that are needed, and removed `set_user` from the bench command.
- Installation commands moved out of the public description into the developer notes.

## 0.3.0

- Anyone can install it, with no manual steps: on install the app creates its API user and keys and registers with Exei. Exei checks the login and connects the store at once, and Exei Settings shows Connected. The site's admin email is sent as a contact so Exei can link the store to the right account.
- If Exei is set to require a claim link instead, the app shows "Waiting for owner" with the link, Check now and Get a new link buttons, and replaces a lost or expired link by itself.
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

# Frappe Cloud Marketplace: listing and submission guide

Everything to paste into the Marketplace dashboard, and the steps in order. Fields marked **FILL IN** need a person at Xcelore.

## 0. Before you start

| Requirement (Frappe's rules) | Status |
|---|---|
| Open source, MIT or GPL-compatible | MIT (`license.txt`) |
| Public GitHub repository that you own | Done: `ashishverma-xcelore/erp-next-connector` is public |
| Supports the current stable Frappe / ERPNext | v15 and v16 declared; **TODO**: prove it by installing on both (see section 6) |
| Unique app name | `exei_connector` (**TODO**: check it is free in the Marketplace) |
| Logo, descriptions, screenshots | Logo and text below; **TODO**: screenshots |
| Valid contact information | **FILL IN**: support email and website |
| App must not push users away from Frappe Cloud | Complies. It only talks to the merchant's own Exei account |

## 1. Listing text

**App name:** `exei_connector`  **App title:** Exei Connector  **Category:** Integrations

**Short description (57 characters, limit 40–80):**
> Sync ERPNext products, stock and orders to Exei AI agents

**Long description:**

> **Exei Connector links your ERPNext site to Exei**, the AI agent platform for e-commerce. Your AI shopping assistant and customer service agent then answer shoppers on your website, WhatsApp, Instagram, Messenger and by phone, using your live ERPNext data.
>
> **Install it and you are connected. No API keys to copy, nothing to configure.** When the app is installed it creates its own read-only user and API key, hands them to Exei over a secure server-to-server call, and *Exei Settings* shows **Connected**. Your Exei team then links the store to your Exei account (it is told the email of your site's administrator so it can match them).
>
> **What your shoppers get**
> - Product answers that use real prices and stock, so sold-out items are never recommended
> - "Where is my order?" answers from Sales Orders, Delivery Notes and Invoices
> - Abandoned cart and reorder reminders (with the Exei Growth Agent)
>
> **What the app does**
> - Sends a signed change event whenever an Item, Price, Stock level, Customer, Order, Delivery, Invoice, Payment or Purchase document changes
> - Retries automatically if Exei is unreachable (back-off from 1 minute up to 1 hour)
> - Shows every event and its delivery status in the *Exei Outbox* list
> - Disconnects cleanly: on uninstall the app's user is disabled and its key stops working
>
> **Safe by design.** The integration user has read-only permission on 24 document types. Nothing is written to your data. Details: see the data and permissions page in the repository.
>
> Requires an Exei account (exei.ai). Works with ERPNext v15 and v16.

**Tags:** AI, Chatbot, E-commerce, WhatsApp, Customer support, Integration

## 2. Screenshots to capture (1280×800, light theme, demo data only)

1. **Exei Settings, not connected**: the page with the *Connect Exei* button. ✅ Captured: `docs/screenshots/01-exei-settings-not-connected.png` (real, from ERPNext v16.64).
2. **Install App dialog** with *Exei Connector* in the list (shows it needs no setup).
3. **Exei Settings, connected**: status Connected, last flush time, pending events 0.
4. **Exei Outbox list** with Sent events (Sales Order, Item, Bin).
5. **Role Permission Manager** showing *Exei Read* with read-only access.
6. *(Optional)* The Exei dashboard showing the store connected.

Never show a real customer name, phone number, email or API key.

## 3. Become a publisher and add the app

1. Frappe Cloud dashboard → **Settings → Profile → Become a Publisher**.
2. Sidebar **Marketplace → New App → Add from GitHub**, authorise GitHub, choose the repository and branch.
3. Wait for *Found Exei Connector (exei_connector)*, then **Add App**. The status is **Draft**.

## 4. Complete the listing

On the app page click **Complete Listing** and finish every step it shows: logo (`exei_connector/public/images/exei-logo.svg`, or export a 512×512 PNG), short and long description, screenshots, contact details, support link, privacy policy link (**FILL IN**).

## 5. Submit and release

1. Tag the release in GitHub (`git tag v0.3.0 && git push origin v0.3.0`; use the version in `exei_connector/__init__.py`).
2. Marketplace app page → **Releases** → **Publish** next to the release. State goes Draft → Awaiting Approval → Approved (or Rejected, with the reviewer's reasons).
3. After approval the release reaches the Marketplace within about a week.
4. For every later version: bump `__version__`, update `CHANGELOG.md`, tag, and press **Publish** again.

## 6. Pre-submission test checklist (do all of it)

- [ ] Clean ERPNext **v16** site: install (it should show Connected by itself), change an Item and an order, uninstall.
- [ ] Clean ERPNext **v15** site: the same.
- [ ] Install while Exei is unreachable: the install still succeeds, Settings shows the error, and it connects by itself once Exei is back.
- [ ] The Exei service the app registers with is deployed at a public https address, so a reviewer's test install can connect.
- [ ] Install fails with a clear message on an unsupported version.
- [ ] Uninstall removes the role and disables the integration user; reinstall works.
- [ ] Outbox keeps sending after a restart; stops after Disconnect.
- [ ] No secret appears in the Error Log, Exei Outbox or browser console.
- [ ] `python -m unittest discover -s tests` passes.

## 7. After listing

Customers on shared Frappe Cloud sites install it from **Site → Apps → Install App** (or the Marketplace page). Point merchants to the connect steps in `README.md`.

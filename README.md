# Exei Connector (Frappe app)

Install on an ERPNext site, click **Connect Exei**, and every store's products, stock, customers, orders, invoices, deliveries, payments and purchases flow into Exei in real time. No API keys to create or copy.

## What it does

| When | What happens automatically |
|---|---|
| **Install** | Creates the integration user, warns about a disabled scheduler or missing `host_name`, connects by itself if `exei_pairing_code` is in site config, and creates the read-only role **Exei Read** (24 DocTypes, read only), the Sales Order field `exei_checkout_id`, and the **Exei Settings** page |
| **Connect Exei** | Creates the API-only user `exei-integration@<site>` (no password, Exei Read role), **generates its API key + secret**, generates an event-signing secret, and sends them **server-to-server** to Exei with a one-time pairing code. Exei verifies the key against this site, then starts importing history |
| **Every change** | `doc_events` hooks on 16 DocTypes write an **Exei Outbox** row in the same transaction as the document (one pending row per document) |
| **Every minute** | The scheduler sends pending rows to Exei, signed with `X-Frappe-Webhook-Signature`; failures retry with backoff (1 min → 1 h, up to 20 tries) |
| **Disconnect** | Tells Exei, rotates the key secret so the old key stops working |
| **Uninstall** | Tells Exei, disables the integration user and removes its key, removes the role. The `exei_checkout_id` field stays (it holds order data) |

Tracked DocTypes: Warehouse, Item Group, Brand, Item, Item Price, Customer, Supplier, Sales Order, Sales Invoice, Delivery Note, Payment Entry, Quotation, Purchase Order, Purchase Receipt, Purchase Invoice, **Bin** (stock levels — the app sees them directly, webhooks could not).

## Install

**Self-hosted bench**

```bash
bench get-app https://github.com/<your-org>/erp-next-connector   # or: bench get-app /path/to/erp-next-connector
bench --site <your-site> install-app exei_connector
bench --site <your-site> migrate
```

**Frappe Cloud** (custom apps need a **private bench group**, plan $25+/month)

1. Push this folder to a GitHub repository.
2. Bench Group → **Apps → Add App → Add from GitHub** → pick the repo → **Validate** → **Add**.
3. **Deploy** the bench group, then Site → **Apps → Install App → Exei Connector**.

Shared Frappe Cloud plans can only install apps listed on the Frappe Cloud Marketplace. Once this app is listed: Site → **Apps → Install App → Exei Connector**. Publishing steps and listing text: [docs/marketplace-listing.md](docs/marketplace-listing.md).

Works with ERPNext **v15 and v16**; install is refused on other versions. What the app reads and sends: [docs/data-and-permissions.md](docs/data-and-permissions.md). Release notes: [CHANGELOG.md](CHANGELOG.md).

## Connect

**Install and nothing else (the normal way).** Install the app from the site's Install App list. It creates the API user, its key and secret and an event secret, registers the store with Exei, and Exei checks the login and connects it. Exei Settings shows **Connected** and the history import starts. The site's admin email is sent as a contact, so Exei can link the store to the right account. If Exei cannot be reached at install, the install still succeeds and registration is retried every minute.

If your Exei service is set to `REGISTRATION_MODE=claim`, Exei Settings shows **Waiting for owner** with a claim link instead, and the store connects when the owner opens it.

**With a pairing code in site config** (self-hosted benches). Before or right after installing, put the pairing code in site config:

```bash
bench --site <your-site> set-config exei_pairing_code EXEI-7K2M-9QXD
bench --site <your-site> set-config exei_url <your Exei URL>            # optional, the default suits most accounts
bench --site <your-site> set-config exei_import_since 2024-01-01        # optional
bench --site <your-site> install-app exei_connector                     # or, if already installed: bench --site <your-site> migrate
```

The app creates the API user, generates its key and secret, and pairs with Exei. The code is removed from site config once used. If Exei is unreachable or the code expired, the install still succeeds and Exei Settings shows the error. Retry with `bench --site <your-site> exei-connect --code <new code>`.

**By hand.**

1. In your Exei dashboard, create a pairing code. It looks like `EXEI-7K2M-9QXD` and is valid for 15 minutes.
2. In ERPNext open **Exei Settings** (`/app/exei-settings`) → **Connect Exei**.
3. Enter the **Exei URL** (the default is correct for most accounts) and the pairing code → **Connect**.
4. Status turns **Connected**; Exei starts importing history; new changes arrive within a minute.

Buttons: **Send pending now**, **Test Exei**, **Reconnect**, **Disconnect**. The **Exei Outbox** list shows every event and its delivery status.

> If the site also has Frappe Webhooks created earlier by the Exei sync service (`pnpm webhooks setup`), remove them (`pnpm webhooks remove`) after connecting the app, so changes are not sent twice.

## Development and testing

Against a development Exei service, use its `https://` address as the Exei URL (for example a tunnel). `http://` is accepted only for `localhost`. Pairing codes are created with `POST /apps/erpnext/pairing-codes` on the service.

## Exei side (erp-sync-service)

| Endpoint | Used by |
|---|---|
| `POST /apps/erpnext/pairing-codes` (x-api-key) | Exei admin: create a one-time code |
| `POST /apps/erpnext/connect` (pairing code) | This app, on Connect |
| `POST /apps/erpnext/register` (public, rate limited) | This app, at install: the store connects at once (or gets a claim link in claim mode) |
| `GET /apps/erpnext/claims/:token` | This app, claim mode only: pending, claimed or expired |
| `POST /apps/erpnext/claims/:token/accept` (x-api-key) | Exei backend, claim mode only |
| `GET /connections?unassigned=true` (x-api-key) | Exei admin: stores that connected themselves and wait for a project |
| `POST /connections/:id/owner` (x-api-key) | Exei admin: link a store to its project and organisation |
| `POST /webhooks/erpnext/:connectionId` (signed) | This app, every minute |
| `POST /apps/erpnext/:connectionId/disconnect` (signed) | This app, on Disconnect / Uninstall |
| `GET /connections` (x-api-key) | Exei admin: every connected store, never keys |

Keys are stored encrypted (AES-256-GCM, `CONNECTION_SECRET_KEY`). Each store has its own connection id and event secret; all data in MongoDB is separated by `connectionId`.

## Tests

```bash
python -m unittest discover -s tests      # signing, retry, event-name and Marketplace-readiness checks (no Frappe needed)
```

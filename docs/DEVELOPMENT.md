# Development notes

For people who run the app on their own bench, develop it, or run the Exei side. The normal install needs none of this: see the [README](../README.md).

## What the app does, in detail

| When | What happens automatically |
|---|---|
| **Install** | Creates the integration user, warns about a disabled scheduler or missing `host_name`, creates the read-only role **Exei Read** (24 DocTypes), the Sales Order field `exei_checkout_id` and the **Exei Settings** page, then registers with Exei. By default Exei logs in with the new key and connects the store at once |
| **Every change** | `doc_events` hooks on 16 DocTypes write an **Exei Outbox** row in the same transaction as the document (one pending row per document) |
| **Every minute** | The scheduler sends pending rows to Exei, signed with `X-Frappe-Webhook-Signature`; failures retry with backoff (1 min → 1 h, up to 20 tries). It also checks for a claim when the app is waiting for its owner |
| **Disconnect** | Tells Exei, rotates the key secret so the old key stops working |
| **Uninstall** | Tells Exei, disables the integration user and removes its key, removes the role |

Tracked DocTypes: Warehouse, Item Group, Brand, Item, Item Price, Web Page, Help Article, Customer, Contact, Address, Supplier, Sales Order, Sales Invoice, Delivery Note, Payment Entry, Quotation, Purchase Order, Purchase Receipt, Purchase Invoice, **Bin** (stock levels: the app sees them directly, webhooks could not).

## Self-hosted bench

```bash
bench get-app https://github.com/ashishverma-xcelore/erp-next-connector
bench --site <your-site> install-app exei_connector
bench --site <your-site> migrate
```

## Other ways to connect

**Claim mode.** If the Exei service runs with `REGISTRATION_MODE=claim`, Exei Settings shows **Waiting for owner** with a claim link, and the store connects when the owner opens it. Buttons: **Check now**, **Get a new link**.

**Pairing code in site config** (self-hosted benches). Before or right after installing:

```bash
bench --site <your-site> set-config exei_pairing_code EXEI-7K2M-9QXD
bench --site <your-site> set-config exei_url <your Exei URL>            # optional
bench --site <your-site> set-config exei_app_url <your Exei dashboard URL>  # where Open Exei goes
bench --site <your-site> set-config exei_import_since 2024-01-01        # optional
bench --site <your-site> install-app exei_connector                     # or, if already installed: bench --site <your-site> migrate
```

The code is removed from site config once used. Retry with `bench --site <your-site> exei-connect --code <new code>`.

**By hand.** Create a pairing code (valid 15 minutes), open **Exei Settings** (`/app/exei-settings`) → **Connect Exei**, enter the code → **Connect**. The address comes from `exei_url` in site config.

If the site also has Frappe Webhooks created earlier by the Exei sync service (`pnpm webhooks setup`), remove them (`pnpm webhooks remove`) after connecting the app, so changes are not sent twice.

## Frappe Cloud, before the app is on the Marketplace

Custom apps need a private bench group. Bench Group → **Apps → Add App → Add from GitHub** → pick the repo → **Validate** → **Add** → **Deploy**, then Site → **Apps → Install App → Exei Connector**. Publishing steps and listing text: [marketplace-listing.md](marketplace-listing.md).

## Against a development Exei service

Use its `https://` address as the Exei URL (for example a tunnel). `http://` is accepted only for `localhost`.

## Exei side (connector-service)

| Endpoint | Used by |
|---|---|
| `POST /apps/erpnext/register` (public, rate limited) | This app, at install: the store connects at once (or gets a claim link in claim mode) |
| `POST /apps/erpnext/pairing-codes` (x-api-key) | Exei admin: create a one-time code |
| `POST /apps/erpnext/connect` (pairing code) | This app, on Connect |
| `GET /apps/erpnext/claims/:token` | This app, claim mode only: pending, claimed or expired |
| `POST /apps/erpnext/claims/:token/accept` (x-api-key) | Exei backend, claim mode only |
| `GET /connections?unassigned=true` (x-api-key) | Exei admin: stores that connected themselves and wait for a project |
| `POST /connections/:id/owner` (x-api-key) | Exei admin: link a store to its project and organisation |
| `POST /webhooks/erpnext/:connectionId` (signed) | This app, every minute |
| `POST /apps/erpnext/:connectionId/disconnect` (signed) | This app, on Disconnect / Uninstall |
| `GET /connections` (x-api-key) | Exei admin: every connected store, never keys |

Keys are stored encrypted (AES-256-GCM, `CF_SECRET_KEY`). Each store has its own connection id and event secret; all data in MongoDB is separated by `connectionId`.

## Tests

```bash
python -m unittest discover -s tests      # signing, retry, naming, claim wiring and Marketplace-readiness checks (no Frappe needed)
```

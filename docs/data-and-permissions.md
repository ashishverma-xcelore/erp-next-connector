# Data and permissions

For merchants and for the Frappe Cloud reviewers: exactly what this app reads, sends and changes.

## What the app creates on install

| Item | Detail |
|---|---|
| Role **Exei Read** | Read-only permission on 24 DocTypes (below). No create, write, delete, submit or export |
| Custom field `exei_checkout_id` on Sales Order | Lets a store website link an order to an Exei chat or checkout session. Kept on uninstall, because it holds order data |
| DocType **Exei Settings** (single) | Connection status and the event-signing secret (a Password field, encrypted by Frappe) |
| DocType **Exei Outbox** | Queue of events waiting to be sent |

It also creates one API-only user `exei-integration@<site>` (no password, role Exei Read) with its own API key and secret. This happens at install, and again if the store is connected by hand with a pairing code.

## DocTypes the integration user can read

Company, Currency, UOM, Warehouse, Item, Item Group, Brand, Item Price, Price List, Bin, Customer, Customer Group, Contact, Address, Territory, Supplier, Supplier Group, Quotation, Sales Order, Sales Invoice, Delivery Note, Payment Entry, Purchase Order, Purchase Receipt, Purchase Invoice, Deleted Document, Exei Wishlist (products a shopper saved on the store website), Web Page and Help Article (published ones are read by Exei's AI from their public links).

## What is sent to Exei

1. **At install (or when connecting):** the site URL and name, the API key and secret of the integration user, the event secret, the app version and the email address of the site's first System Manager (as a contact, so Exei can link the store to the right account). This happens once, server-to-server over HTTPS. A manual connection sends a one-time pairing code instead of the contact email.
2. **On every change** to the 16 tracked DocTypes: a small signed message with the document type, name, modified time and event name. It contains **no document content**. Exei then reads the full document with the API key.
3. **During sync:** Exei reads the documents above through the Frappe REST API, using the read-only user.

Customer data (names, phones, emails, addresses, order history) is therefore readable by Exei once connected. The merchant must have an agreement with Exei covering that data.

## What the app can change

Only its own records: Exei Settings, Exei Outbox, and the integration user and its keys. It does **not** write to Items, Orders, Customers or any other business data.

## Security notes

- Events are signed with HMAC-SHA256 (`X-Frappe-Webhook-Signature`) using a per-site secret.
- A pairing code, when used, is single use and expires after 15 minutes.
- **Disconnect** rotates the key secret, so the old key stops working at once.
- **Uninstall** tells Exei, disables the integration user, removes its key and deletes the role.
- Exei stores the site's API secret encrypted (AES-256-GCM).

## Removing access manually

Disable the user `exei-integration@<site>` (User list), or uninstall the app.

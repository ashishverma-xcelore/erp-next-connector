# Privacy Policy: Exei Connector

*Draft for review by Xcelore before publication. Effective date: to be set on publication.*

Exei Connector ("the app") is a free, open source Frappe app published by Xcelore. It connects your ERPNext site to your account on Exei, so that Exei's AI agents can answer your shoppers using your live store data. This page says what the app itself collects and sends. The full technical list is in [data-and-permissions.md](data-and-permissions.md).

## What the app sends to Exei

- **When it is installed:** your site's address and name, the API key and secret of the read-only user the app creates, a signing secret, the app version, and the email address of your site's first System Manager (used only as a contact so Exei can link the store to your account).
- **When something changes in ERPNext:** a small signed notice with the document type, document name, modified time and event name. The notice contains no document content.
- **When Exei syncs:** Exei reads the documents the app is allowed to see, using the read-only user: items, prices, stock, customers, suppliers, sales orders and invoices, delivery notes, payments, quotations and purchase documents. These can contain customer names, phone numbers, email addresses and addresses.
- **Published pages:** Exei's AI reads your published Web Pages and Help Articles, such as policies and FAQs, from their public links, so it can answer shoppers from them. Unpublishing or deleting a page removes its link.

## What the app does not do

- It does not write to your business data. It only keeps its own records: Exei Settings, Exei Outbox, and its API user.
- It does not collect data about the people who use your ERPNext site, and it does not send anything to anyone except your Exei service.
- It contains no advertising or analytics.

## Who receives the data

Exei, the AI agent platform, receives the data above. How Exei stores, uses and protects it is covered by your agreement with Exei and by Exei's own privacy policy, not by this page. You are responsible for having the right to share your customers' data with Exei.

## Security

- Notices are signed (HMAC-SHA256) with a secret that belongs to your site only.
- The API secret is held by Exei in encrypted form.
- Every request uses HTTPS.

## Your control

- **Disconnect** in Exei Settings tells Exei and makes the old key stop working at once.
- **Uninstalling** the app disables its user and removes its key.
- You can also disable the user `exei-integration@<your site>` at any time.
- To ask Exei to delete the data it already holds, contact Exei.

## Contact

Questions about the app: open an issue at https://github.com/ashishverma-xcelore/erp-next-connector/issues

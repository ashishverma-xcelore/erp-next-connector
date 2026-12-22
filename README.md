# Exei Connector

Connect your ERPNext site to **Exei**, the AI agent platform for e-commerce. Your AI shopping assistant and customer service agent answer shoppers using your live ERPNext data: real prices, real stock and real order status.

**Install it and you are connected.** There are no API keys to copy and nothing to configure. When the app is installed it creates its own read-only user and API key and hands them to Exei over a secure server-to-server call. Exei Settings then shows **Connected**, and Exei starts importing your history.

## What your shoppers get

- Product answers that use real prices and stock, so sold-out items are never recommended
- "Where is my order?" answers from Sales Orders, Delivery Notes and Invoices
- Abandoned cart and reorder reminders (with the Exei Growth Agent)

## How it works

| When | What happens |
|---|---|
| **Install** | Creates a read-only role (**Exei Read**), an API-only user for Exei, and the **Exei Settings** page, then connects to Exei by itself |
| **Every change** | When an Item, Price, Stock level, Customer, Order, Delivery, Invoice, Payment or Purchase document changes, the app records a small signed notice |
| **Every minute** | The notices are sent to Exei. If Exei is unreachable they are retried automatically (1 minute up to 1 hour) |
| **Disconnect** | Tells Exei and stops its access at once |
| **Uninstall** | Disables the app's user and removes its key. The `exei_checkout_id` field on Sales Order stays, because it holds order data |

The **Exei Outbox** list shows every notice and whether it was delivered. Buttons in Exei Settings: **Send pending now**, **Test Exei**, **Disconnect**.

## Safe by design

- The app's user has **read-only** permission on 24 document types. Nothing in your data is changed.
- The key is created on your site and sent straight to Exei. It is never shown on screen and is stored encrypted at Exei.
- Exei Settings is for System Managers only.

What exactly is read and sent: [docs/data-and-permissions.md](docs/data-and-permissions.md).

## Install

On Frappe Cloud: your site → **Apps** → **Install App** → **Exei Connector**.

Self-hosted:

```bash
bench get-app https://github.com/ashishverma-xcelore/erp-next-connector
bench --site <your-site> install-app exei_connector
bench --site <your-site> migrate
```

Works with ERPNext **v15 and v16**. The install is refused on other versions.

Requires an Exei account. Release notes: [CHANGELOG.md](CHANGELOG.md). Developer notes, manual connection options and the Exei side of the protocol: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## License

MIT

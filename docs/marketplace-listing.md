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

| Field | Content |
|---|---|
| App name | `exei_connector` |
| Title | Exei: AI Agents for E-commerce |
| Publisher | Exei by Xcelore |
| Email | support@exei.ai |
| Categories | E-commerce, Communication |
| Website | https://exei.ai |
| Support | https://exei.ai/contact-us |
| Documentation | https://exei.ai/user-guide |
| Terms of Service | https://exei.ai/terms-and-conditions |
| Privacy Policy | https://exei.ai/privacy-policy |
| Price | Free |

**Short description (limit 40–80 characters):**
> AI agents that answer shoppers with your ERPNext products, prices and stock

**Long description:**

> Exei gives your store AI agents that talk to shoppers on your website, WhatsApp, Instagram, Messenger and phone calls. This app connects your ERPNext catalog to them.
>
> **What you get with ERPNext**
> - Answers about your products that use your ERPNext items and prices
> - Product suggestions from your catalog, with product cards in the chat
> - Stock and price changes sent to Exei after you save them
>
> **You stay in control**
> - Set each agent's name, greeting, look and handoff rules
> - Add your store policies, help documents and FAQs
> - See conversations from every channel in one inbox, and take over a chat
>
> **How it connects**
> Install the app. It creates its own read-only user and key and hands them to Exei. There are no keys to copy. The app does not change your ERPNext data, apart from adding one field, `exei_checkout_id`, to Sales Order.
>
> **Free.** The Exei Connector app is free.
>
> Works with ERPNext v15 and v16. Help: support@exei.ai and https://exei.ai/user-guide

**Tags:** AI, Chatbot, E-commerce, WhatsApp, Customer support, Integration

Do not add these until Exei can do them with ERPNext data: order status answers, COD confirmation, abandoned cart or reorder reminders.

## 2. Screenshots (demo data only)

| File | Shows | State |
|---|---|---|
| `screenshots/01-exei-settings-not-connected.png` | Exei Settings before connecting | Ready |
| `screenshots/02-exei-agents.png` | The agents in Exei | Ready |
| `screenshots/03-exei-chat-widget-design.png` | Chat design settings | Ready |
| To capture | Exei Settings, connected | Needed |
| To capture | Exei Outbox with sent events | Needed |
| To capture | A chat answering about a demo product | Needed |

![Exei Settings, not connected](screenshots/01-exei-settings-not-connected.png)

![Exei agents](screenshots/02-exei-agents.png)

![Chat design settings](screenshots/03-exei-chat-widget-design.png)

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

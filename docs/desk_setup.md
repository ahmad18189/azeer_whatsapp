# WhatsApp via Azeer (Desk)

Provider: [Azeer API](https://docs.azeer.com/) (`https://api.mottasl.ai/v1`)  
Frappe app: `azeer_whatsapp`  
Desk workspace: **Azeer WhatsApp**

Do **not** send invoices through Meta Cloud API / `frappe_whatsapp` anymore.

## 1. Azeer Settings

Desk → **Azeer WhatsApp** → **Azeer Settings**.

| Field | Value |
| --- | --- |
| Enabled | checked |
| API Token | Bearer token from Azeer → Settings → Webhooks & APIs |
| Base URL | `https://api.mottasl.ai/v1` |
| Default Invoice Template | `sales_invoice_ar-ar` after sync |

Webhook URL (auto-filled from your site):

```
https://<your-site>/api/method/azeer_whatsapp.api.webhook.webhook
```

Buttons:

1. **Test Connection** — `GET /partner/templates`
2. **Sync Templates** — upsert **Azeer Template** rows
3. **Register Webhooks** — `incoming_msg`, `outgoing_msg`, `message_status_changed`, `template_approved`

The same buttons are on the **Setup Guide** page (`/app/azeer-whatsapp-help`).

## 2. Invoice template (Azeer dashboard, not ERP)

Azeer has **no create-template API**. Create in Azeer **Templates App**:

- Name: `sales_invoice_ar`
- Language: `ar`
- Category: Utility
- Header: Document
- Body: `مرحباً {{1}}، مرفق فاتورة رقم {{2}} بتاريخ {{3}} بمبلغ {{4}} ريال.`

Then in ERP: **Azeer Template** list → **Sync from Azeer**. Status must be **approved** before sending.

Other templates (for example missed-call follow-ups) are not used for invoices.

## 3. Send from Sales Invoice

Submitted invoices only → **إرسال عبر واتساب**. Status fields: Queued / Sent / Delivered / Read / Failed.

## 4. Privacy Policy URL

If a privacy URL is required, use your site’s public privacy page (often `/privacy`).

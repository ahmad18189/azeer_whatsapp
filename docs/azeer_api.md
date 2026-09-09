# Azeer (Mottasl) API notes

Base URL: `https://api.mottasl.ai/v1`  
Docs: https://docs.azeer.com/

Auth: `Authorization: Bearer <token>` from Azeer → Settings → Webhooks & APIs.

## Used by this app

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/partner/templates` | Test connection + sync templates |
| POST | `/message/send` | Send template / document / text |
| GET | `/webhook/` | List existing webhooks (reuse on sync) |
| POST | `/webhook` | Create webhook only if that event is missing |
| PUT | `/webhook/{id}` | Update URL/token if an existing webhook is stale |

Webhook receiver (auto-filled from your site):

```
https://<your-site>/api/method/azeer_whatsapp.api.webhook.webhook
```

Events registered: `incoming_msg`, `outgoing_msg`, `message_status_changed`, `template_approved`.

## Templates

Templates cannot be created via API. Create them in the Azeer dashboard, then sync.

Invoice template expected by ERP:

- `template_id`: `sales_invoice_ar` (also accepts `sales_invoice`, `invoice_created`)
- Language: `ar`
- Header: DOCUMENT (PDF URL in `header_url`)
- Body params: customer name, invoice name, posting date, grand total

## Token

Store only in **Azeer Settings → API Token** (Password field). Never commit it.

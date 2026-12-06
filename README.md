# Azeer WhatsApp

Frappe / ERPNext app that sends **Sales Invoices** to customers on WhatsApp through **[Azeer](https://docs.azeer.com/)** (`https://api.mottasl.ai/v1`). It does **not** use Meta Cloud API.

After install, Desk shows a workspace named **Azeer WhatsApp** with settings, templates, messages, webhook logs, number cards, and a setup guide.

## What it does

- Sends a submitted Sales Invoice PDF on WhatsApp from the invoice form (**إرسال عبر واتساب**).
- Uses an Azeer **Utility** template with a **Document** header (`sales_invoice_ar`, Arabic).
- Stores outgoing/incoming messages in **Azeer Message**.
- Receives Azeer webhooks for delivery / read / failed and writes the status back on the invoice.
- Syncs templates from Azeer (templates are created in the Azeer dashboard, not via API).

Do **not** put the API token in git. Save it only in **Azeer Settings**.

## Install

Requires Frappe **v15+** and a working bench.

```bash
cd /path/to/frappe-bench

bench get-app azeer_whatsapp https://github.com/ahmad18189/azeer_whatsapp.git
bench --site your.site.name install-app azeer_whatsapp
bench --site your.site.name migrate
bench --site your.site.name clear-cache
```

If the app folder is already on the server:

```bash
bench get-app azeer_whatsapp /path/to/azeer_whatsapp
bench --site your.site.name install-app azeer_whatsapp
bench --site your.site.name migrate
```

Replace `your.site.name` with your Frappe site name.

## Setup after install

1. Open Desk → **Azeer WhatsApp** → **Azeer Settings**.
2. Enable the app, paste the Azeer Bearer token (Azeer → Settings → Webhooks & APIs).
3. Base URL: `https://api.mottasl.ai/v1`
4. Click **Test Connection**, then **Sync Templates**, then **Register Webhooks**.
5. In the Azeer dashboard, create template `sales_invoice_ar` (language `ar`, Utility, Document header). Wait until status is **approved**.
6. Set **Default Invoice Template** to `sales_invoice_ar-ar`.
7. Open a **submitted** Sales Invoice → **إرسال عبر واتساب**.

Webhook URL (filled automatically):

```
https://your-site/api/method/azeer_whatsapp.api.webhook.webhook
```

## Tools

| Tool | Where |
| --- | --- |
| Test Connection / Sync Templates / Register Webhooks | Azeer Settings, or Setup Guide (`/app/azeer-whatsapp-help`) |
| Send invoice | Submitted Sales Invoice → **إرسال عبر واتساب** |
| Messages & delivery status | **Azeer Message** |
| Webhook log | **Azeer Webhook Log** |

More detail: [Desk setup](docs/desk_setup.md) · [Azeer API notes](docs/azeer_api.md)

---

# أزير واتساب

تطبيق Frappe / ERPNext لإرسال **فواتير المبيعات** للعملاء عبر واتساب من خلال منصة **[أزير](https://docs.azeer.com/)** (`https://api.mottasl.ai/v1`). التطبيق **لا يستخدم** واجهة ميتا (Meta Cloud API).

بعد التثبيت يظهر في المكتب مساحة عمل باسم **Azeer WhatsApp** فيها الإعدادات والقوالب والرسائل وسجل الويب هوك ودليل الإعداد.

## ماذا يفعل التطبيق؟

- إرسال فاتورة مبيعات مُعتمدة (Submitted) مع ملف PDF على واتساب من شاشة الفاتورة (**إرسال عبر واتساب**).
- استخدام قالب أزير من نوع **Utility** مع ترويسة **مستند** باسم `sales_invoice_ar` وباللغة العربية.
- حفظ الرسائل الصادرة والواردة في **Azeer Message**.
- استقبال إشعارات أزير (تسليم / قراءة / فشل) وتحديث حالة الواتساب على الفاتورة.
- مزامنة القوالب من أزير (إنشاء القالب يتم من لوحة أزير، وليس من خلال الـ API).

**لا تحفظ رمز الـ API في git.** ضعه فقط في **Azeer Settings**.

## طريقة التثبيت

يحتاج Frappe الإصدار **15** أو أحدث، وbench جاهز:

```bash
cd /path/to/frappe-bench

bench get-app azeer_whatsapp https://github.com/ahmad18189/azeer_whatsapp.git
bench --site your.site.name install-app azeer_whatsapp
bench --site your.site.name migrate
bench --site your.site.name clear-cache
```

إذا كان مجلد التطبيق موجوداً على السيرفر مسبقاً:

```bash
bench get-app azeer_whatsapp /path/to/azeer_whatsapp
bench --site your.site.name install-app azeer_whatsapp
bench --site your.site.name migrate
```

استبدل `your.site.name` باسم موقع Frappe عندك.

## الإعداد بعد التثبيت

1. المكتب → **Azeer WhatsApp** → **Azeer Settings**.
2. فعّل التطبيق، والصق رمز أزير (Bearer) من أزير ← الإعدادات → Webhooks & APIs.
3. رابط الـ API: `https://api.mottasl.ai/v1`
4. اضغط **Test Connection** ثم **Sync Templates** ثم **Register Webhooks**.
5. من لوحة أزير أنشئ القالب `sales_invoice_ar` (لغة `ar`، Utility، ترويسة مستند). انتظر حتى تصبح الحالة **approved**.
6. عيّن **Default Invoice Template** على `sales_invoice_ar-ar`.
7. افتح فاتورة مبيعات **معتمدة** → **إرسال عبر واتساب**.

رابط الويب هوك (يُعبأ تلقائياً):

```
https://your-site/api/method/azeer_whatsapp.api.webhook.webhook
```

## الأدوات

| الأداة | المكان |
| --- | --- |
| اختبار الاتصال / مزامنة القوالب / تسجيل الويب هوك | Azeer Settings أو دليل الإعداد (`/app/azeer-whatsapp-help`) |
| إرسال الفاتورة | فاتورة مبيعات معتمدة → **إرسال عبر واتساب** |
| الرسائل وحالة التسليم | **Azeer Message** |
| سجل الويب هوك | **Azeer Webhook Log** |

تفاصيل إضافية: [إعداد المكتب](docs/desk_setup.md) · [ملاحظات واجهة أزير](docs/azeer_api.md)

---

## Author

Built by **Ahmed Abdelrahman** (أحمد عبد الرحمن), CTO and business, technology & AI consultant. I help companies turn business problems into working systems: AI agents and assistants, operations platforms, integrations, automation and fractional CTO leadership.

Need help with this project or something similar? [Website](https://ahmad18189.github.io/) · [LinkedIn](https://www.linkedin.com/in/ahmad18189/) · [GitHub](https://github.com/ahmad18189) · [ahmad18189@gmail.com](mailto:ahmad18189@gmail.com)

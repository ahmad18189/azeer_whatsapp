# Copyright (c) 2026, Rawabit

"""Sales Invoice WhatsApp send via Azeer."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cstr, now_datetime

from azeer_whatsapp.azeer_whatsapp.doctype.azeer_message.azeer_message import dump_body_params
from azeer_whatsapp.utils import (
	get_public_site_url,
	normalize_saudi_whatsapp_number,
	require_whatsapp_number,
)

TEMPLATE_ID = "sales_invoice_ar"
INVOICE_TEMPLATE_IDS = ("sales_invoice_ar", "sales_invoice", "invoice_created")
DEFAULT_PRINT_FORMAT = "ZATCA Phase 2 Print Format"

STATUS_LABELS = {
	"queued": "Queued",
	"success": "Sent",
	"sent": "Sent",
	"delivered": "Delivered",
	"read": "Read",
	"received": "Received",
	"failed": "Failed",
}


def get_invoice_print_format() -> str:
	value = frappe.db.get_value(
		"Property Setter",
		{"doc_type": "Sales Invoice", "property": "default_print_format"},
		"value",
	)
	return value or DEFAULT_PRINT_FORMAT


def invoice_pdf_url(doc) -> str:
	from urllib.parse import urlencode

	key = doc.get_document_share_key(no_expiry=True)
	params = urlencode(
		{
			"doctype": "Sales Invoice",
			"name": doc.name,
			"format": get_invoice_print_format(),
			"no_letterhead": 0,
			"key": key,
		}
	)
	return f"{get_public_site_url()}/api/method/frappe.utils.print_format.download_pdf?{params}"


def resolve_invoice_mobile(doc) -> str:
	candidates = [
		doc.get("custom_whatsapp_to"),
		doc.get("contact_mobile"),
		doc.get("mobile_no"),
	]
	contact_person = doc.get("contact_person")
	if contact_person and frappe.db.exists("Contact", contact_person):
		candidates.append(frappe.db.get_value("Contact", contact_person, "mobile_no"))
		candidates.append(frappe.db.get_value("Contact", contact_person, "phone"))

	customer = doc.get("customer")
	if customer:
		candidates.append(frappe.db.get_value("Customer", customer, "mobile_no"))
		contact = frappe.db.get_value(
			"Dynamic Link",
			{
				"link_doctype": "Customer",
				"link_name": customer,
				"parenttype": "Contact",
			},
			"parent",
		)
		if contact:
			candidates.append(frappe.db.get_value("Contact", contact, "mobile_no"))
			candidates.append(frappe.db.get_value("Contact", contact, "phone"))

	for raw in candidates:
		normalized = normalize_saudi_whatsapp_number(raw)
		if len(normalized) >= 11:
			return normalized
	return ""


def get_invoice_template_name() -> str | None:
	settings = frappe.get_single("Azeer Settings")
	if settings.default_invoice_template and frappe.db.exists(
		"Azeer Template", settings.default_invoice_template
	):
		return settings.default_invoice_template

	rows = []
	for template_id in INVOICE_TEMPLATE_IDS:
		rows = frappe.get_all(
			"Azeer Template",
			filters={"template_id": template_id},
			fields=["name", "language", "status"],
			order_by="modified desc",
		)
		if rows:
			break
	if not rows:
		return None
	for row in rows:
		if (row.language or "").lower().startswith("ar"):
			return row.name
	return rows[0].name


def display_status(raw: str | None) -> str:
	if not raw:
		return "Queued"
	return STATUS_LABELS.get(cstr(raw).lower(), cstr(raw).title())


def get_setup_status() -> dict:
	errors = []
	settings = None
	if frappe.db.exists("DocType", "Azeer Settings"):
		settings = frappe.get_single("Azeer Settings")

	if not settings or not settings.enabled:
		errors.append(_("Enable Azeer Settings and save the API token."))
	elif not settings.api_token:
		errors.append(_("Set the Azeer API Token in Azeer Settings."))

	template_name = get_invoice_template_name()
	template = None
	if template_name:
		template = frappe.db.get_value(
			"Azeer Template",
			template_name,
			["name", "status", "header_type", "template_id", "language"],
			as_dict=True,
		)

	if not template_name:
		errors.append(
			_(
				"No Azeer invoice template. Create sales_invoice_ar in the Azeer dashboard "
				"(Utility, Document header), then Sync Templates."
			)
		)
	elif template and cstr(template.status).lower() not in ("approved", ""):
		errors.append(
			_("Template {0} status is {1}. Wait until Azeer status is approved.").format(
				template.name, template.status
			)
		)

	return {
		"ok": not errors,
		"errors": errors,
		"account": "Azeer",
		"template": template_name,
		"webhook_url": (settings.webhook_url if settings else "")
		or (get_public_site_url() + "/api/method/azeer_whatsapp.api.webhook.webhook"),
		"print_format": get_invoice_print_format(),
	}


def set_invoice_whatsapp(name: str, values: dict):
	frappe.db.set_value("Sales Invoice", name, values, update_modified=False)


def sync_azeer_status_to_invoice(msg_doc, method=None):
	if getattr(msg_doc, "reference_doctype", None) != "Sales Invoice" or not msg_doc.reference_name:
		return
	if not frappe.db.exists("Sales Invoice", msg_doc.reference_name):
		return
	values = {
		"custom_whatsapp_message": msg_doc.name,
		"custom_whatsapp_status": display_status(msg_doc.status),
	}
	if msg_doc.to:
		values["custom_whatsapp_to"] = (
			normalize_saudi_whatsapp_number(msg_doc.to) or msg_doc.to
		)
	if cstr(msg_doc.status).lower() == "failed":
		values["custom_whatsapp_last_error"] = cstr(msg_doc.error or msg_doc.status)[:500]
	set_invoice_whatsapp(msg_doc.reference_name, values)


@frappe.whitelist()
def get_sales_invoice_preview(name: str) -> dict:
	doc = frappe.get_doc("Sales Invoice", name)
	doc.check_permission("read")
	setup = get_setup_status()
	mobile = resolve_invoice_mobile(doc)
	return {
		"name": doc.name,
		"customer": doc.customer,
		"customer_name": doc.customer_name,
		"posting_date": cstr(doc.posting_date),
		"grand_total": doc.grand_total,
		"currency": doc.currency,
		"mobile": mobile,
		"print_format": setup["print_format"],
		"setup_ok": setup["ok"],
		"setup_errors": setup["errors"],
		"template": setup["template"],
		"account": setup["account"],
		"docstatus": doc.docstatus,
	}


@frappe.whitelist()
def send_sales_invoice(name: str, to: str | None = None) -> dict:
	doc = frappe.get_doc("Sales Invoice", name)
	doc.check_permission("read")
	if doc.docstatus != 1:
		frappe.throw(_("Submit the Sales Invoice before sending it on WhatsApp."))

	setup = get_setup_status()
	if not setup["ok"]:
		frappe.throw("<br>".join(setup["errors"]))

	mobile = require_whatsapp_number(to)

	template_name = setup["template"]
	pdf_url = invoice_pdf_url(doc)
	body_params = [
		doc.customer_name or doc.customer,
		doc.name,
		cstr(doc.posting_date),
		f"{doc.grand_total:.2f}",
	]

	set_invoice_whatsapp(
		doc.name,
		{
			"custom_whatsapp_to": mobile,
			"custom_whatsapp_status": "Queued",
			"custom_whatsapp_last_error": "",
			"custom_whatsapp_sent_on": now_datetime(),
		},
	)

	try:
		msg = frappe.get_doc(
			{
				"doctype": "Azeer Message",
				"label": _("Sales Invoice {0}").format(doc.name),
				"type": "Outgoing",
				"to": mobile,
				"content_type": "template",
				"template": template_name,
				"header_url": pdf_url,
				"attach": pdf_url,
				"body_params": dump_body_params(body_params),
				"reference_doctype": "Sales Invoice",
				"reference_name": doc.name,
			}
		)
		msg.flags.ignore_permissions = True
		msg.insert(ignore_permissions=True)
	except Exception as exc:
		set_invoice_whatsapp(
			doc.name,
			{
				"custom_whatsapp_status": "Failed",
				"custom_whatsapp_last_error": cstr(exc)[:500],
			},
		)
		raise

	set_invoice_whatsapp(
		doc.name,
		{
			"custom_whatsapp_message": msg.name,
			"custom_whatsapp_status": display_status(msg.status) if msg.status else "Sent",
			"custom_whatsapp_last_error": "",
		},
	)
	return {
		"message": msg.name,
		"status": display_status(msg.status) if msg.status else "Sent",
		"to": mobile,
	}

# Copyright (c) 2026, Rawabit

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cstr

from azeer_whatsapp.api.client import (
	AzeerAPIError,
	create_webhook,
	list_templates,
	list_webhooks,
	update_webhook,
)
from azeer_whatsapp.utils import get_public_site_url


def parse_template_row(row: dict) -> dict:
	"""Normalize an Azeer template payload into Azeer Template fields."""
	template_id = cstr(
		row.get("template_id")
		or row.get("name")
		or row.get("template_name")
		or row.get("id")
	)
	language = cstr(row.get("language") or row.get("language_code") or "ar")
	status = cstr(row.get("status") or "")
	category = cstr(row.get("category") or "").upper()
	if category not in ("UTILITY", "MARKETING", "AUTHENTICATION"):
		category = "UTILITY" if category else ""

	header_type = ""
	body = ""
	components = row.get("components") or row.get("component") or []
	if isinstance(components, str):
		components = []
	for comp in components if isinstance(components, list) else []:
		ctype = cstr(comp.get("type") or "").upper()
		if ctype == "HEADER":
			header_type = cstr(comp.get("format") or comp.get("header_type") or "").upper()
		elif ctype == "BODY":
			body = cstr(comp.get("text") or "")

	if not header_type:
		header_type = cstr(row.get("header_type") or row.get("header") or "").upper()
	if not body:
		body = cstr(row.get("body") or row.get("text") or "")

	return {
		"template_id": template_id,
		"language": language,
		"status": status.lower() if status else status,
		"category": category,
		"header_type": header_type if header_type in ("TEXT", "DOCUMENT", "IMAGE") else "",
		"body": body,
		"components_json": row,
		"azeer_numeric_id": cstr(row.get("id") or "") if str(row.get("id") or "").isdigit() else "",
		"field_names": "customer_name,name,posting_date,grand_total"
		if template_id in ("sales_invoice_ar", "sales_invoice", "invoice_created")
		else "",
	}


@frappe.whitelist()
def sync_templates() -> dict:
	rows = list_templates()
	created = 0
	updated = 0
	for row in rows:
		if not isinstance(row, dict):
			continue
		values = parse_template_row(row)
		if not values["template_id"]:
			continue
		existing = frappe.db.get_value(
			"Azeer Template",
			{"template_id": values["template_id"], "language": values["language"]},
			"name",
		)
		if existing:
			doc = frappe.get_doc("Azeer Template", existing)
			doc.update(values)
			doc.save(ignore_permissions=True)
			updated += 1
		else:
			doc = frappe.get_doc({"doctype": "Azeer Template", **values})
			doc.insert(ignore_permissions=True)
			created += 1

	return {"created": created, "updated": updated, "count": len(rows)}


@frappe.whitelist()
def test_connection() -> dict:
	rows = list_templates()
	return {"ok": True, "template_count": len(rows)}


def _webhook_id(row: dict) -> str:
	return cstr(row.get("id") or row.get("webhook_id") or "")


def _webhook_by_event(rows: list) -> dict:
	by_event = {}
	for row in rows:
		event = cstr(row.get("event") or "")
		if event and event not in by_event:
			by_event[event] = row
	return by_event


@frappe.whitelist()
def register_webhooks() -> dict:
	"""Create missing Azeer webhooks, or reuse the ones already registered for this business."""
	settings = frappe.get_single("Azeer Settings")
	expected_url = get_public_site_url() + "/api/method/azeer_whatsapp.api.webhook.webhook"
	if settings.webhook_url != expected_url:
		settings.webhook_url = expected_url

	existing_rows = list_webhooks()
	existing = _webhook_by_event(existing_rows)

	# Keep the token Azeer already uses so incoming events still validate.
	for event in ("incoming_msg", "outgoing_msg", "message_status_changed", "template_approved"):
		row = existing.get(event) or {}
		token = cstr(row.get("securetoken") or "")
		url = cstr(row.get("url") or "").rstrip("/")
		if token and url.rstrip("/") == settings.webhook_url.rstrip("/"):
			settings.webhook_secure_token = token
			break
	if not settings.webhook_secure_token:
		settings.webhook_secure_token = frappe.generate_hash(length=24)
	settings.save(ignore_permissions=True)

	events = [
		("incoming_msg", "ERP incoming WhatsApp"),
		("outgoing_msg", "ERP outgoing WhatsApp"),
		("message_status_changed", "ERP message status"),
		("template_approved", "ERP template approved"),
	]
	ids = []
	errors = []
	notes = []
	created = 0
	reused = 0
	updated = 0
	for event, desc in events:
		name = f"erp-{event}"
		row = existing.get(event)
		try:
			if row:
				wid = _webhook_id(row)
				current_url = cstr(row.get("url") or "").rstrip("/")
				current_token = cstr(row.get("securetoken") or "")
				needs_update = current_url != settings.webhook_url.rstrip("/") or (
					current_token and current_token != cstr(settings.webhook_secure_token)
				)
				if needs_update and wid:
					try:
						update_webhook(wid, event, name, desc)
						updated += 1
						notes.append(f"{event}: updated existing webhook ({wid})")
					except AzeerAPIError:
						reused += 1
						notes.append(f"{event}: already registered ({wid or 'no id'})")
				else:
					reused += 1
					notes.append(f"{event}: already registered ({wid or 'no id'})")
				ids.append(f"{event}:{wid}" if wid else event)
				continue

			resp = create_webhook(event, name, desc)
			data = resp.get("data") if isinstance(resp, dict) else resp
			wid = ""
			if isinstance(data, dict):
				wid = cstr(data.get("id") or data.get("webhook_id") or "")
			ids.append(f"{event}:{wid}" if wid else event)
			created += 1
			notes.append(f"{event}: created ({wid})")
		except Exception as exc:
			msg = cstr(exc)
			if "unique_webhook" in msg.lower() or "duplicate key" in msg.lower():
				wid = _webhook_id(row) if row else ""
				reused += 1
				notes.append(f"{event}: already registered ({wid or 'no id'})")
				ids.append(f"{event}:{wid}" if wid else event)
			else:
				errors.append(f"{event}: {msg[:200]}")
				if row:
					wid = _webhook_id(row)
					ids.append(f"{event}:{wid}" if wid else event)

	settings.azeer_webhook_ids = "\n".join(ids)
	settings.save(ignore_permissions=True)
	return {
		"ids": ids,
		"errors": errors,
		"notes": notes,
		"created": created,
		"updated": updated,
		"reused": reused,
		"webhook_url": settings.webhook_url,
	}


@frappe.whitelist()
def get_help_status() -> dict:
	"""Live setup status for the Azeer WhatsApp workspace / help page."""
	from azeer_whatsapp.invoice import get_setup_status

	settings = None
	if frappe.db.exists("DocType", "Azeer Settings"):
		settings = frappe.get_single("Azeer Settings")

	templates = []
	if frappe.db.exists("DocType", "Azeer Template"):
		templates = frappe.get_all(
			"Azeer Template",
			fields=["name", "template_id", "language", "status", "header_type", "category"],
			order_by="template_id, language",
		)

	setup = get_setup_status()
	return {
		"enabled": bool(settings and settings.enabled),
		"token_set": bool(settings and settings.api_token),
		"base_url": settings.base_url if settings else "",
		"webhook_url": setup.get("webhook_url") or "",
		"webhook_ids": settings.azeer_webhook_ids if settings else "",
		"default_invoice_template": settings.default_invoice_template if settings else "",
		"templates": templates,
		"setup": setup,
		"docs": {
			"azeer": "https://docs.azeer.com/",
			"privacy": get_public_site_url() + "/privacy",
		},
	}

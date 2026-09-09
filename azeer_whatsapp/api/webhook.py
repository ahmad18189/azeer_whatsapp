# Copyright (c) 2026, Rawabit

from __future__ import annotations

import json

import frappe
from frappe.utils import cstr


def _parse_body():
	if getattr(frappe.request, "data", None):
		try:
			return json.loads(frappe.request.data)
		except Exception:
			pass
	return frappe.local.form_dict or {}


def _token_ok(payload: dict) -> bool:
	settings = frappe.get_single("Azeer Settings")
	expected = cstr(settings.webhook_secure_token)
	if not expected:
		return True
	headers = frappe.request.headers if frappe.request else {}
	candidates = [
		payload.get("securetoken"),
		payload.get("secure_token"),
		headers.get("X-Secure-Token"),
		headers.get("X-Azeer-Token"),
		headers.get("X-Webhook-Token"),
	]
	return expected in [cstr(c) for c in candidates if c] or expected in cstr(
		headers.get("Authorization") or ""
	)


@frappe.whitelist(allow_guest=True)
def webhook():
	"""Azeer webhook receiver."""
	payload = _parse_body()
	if not isinstance(payload, dict):
		payload = {"raw": payload}

	event = cstr(
		payload.get("webhook_event_type")
		or payload.get("event")
		or payload.get("type")
		or "unknown"
	)
	ok = _token_ok(payload)
	frappe.get_doc(
		{
			"doctype": "Azeer Webhook Log",
			"event": event,
			"securetoken_ok": 1 if ok else 0,
			"payload": payload,
		}
	).insert(ignore_permissions=True)

	if event in ("incoming_msg", "outgoing_msg"):
		_upsert_message_from_event(payload, event)
	elif event in ("message_status_changed",):
		_update_status(payload)
	elif event in ("template_approved",):
		_mark_template_approved(payload)

	return {"success": True}


def _upsert_message_from_event(payload: dict, event: str):
	wamid = cstr(payload.get("id") or payload.get("wamid") or "")
	message_id = cstr(payload.get("message_id") or "")
	name = None
	if wamid:
		name = frappe.db.get_value("Azeer Message", {"message_id": wamid}, "name")
	if not name and message_id:
		name = frappe.db.get_value("Azeer Message", {"azeer_id": message_id}, "name")

	direction = "Incoming" if event == "incoming_msg" or payload.get("direction") == "in" else "Outgoing"
	raw_type = cstr(payload.get("message_type") or "text").lower()
	content_type = raw_type if raw_type in ("template", "text", "document", "image") else "text"
	values = {
		"type": direction,
		"from_number": cstr(payload.get("from") or ""),
		"to": cstr(payload.get("to") or ""),
		"content_type": content_type,
		"body": cstr(payload.get("text") or ""),
		"message_id": wamid or message_id,
		"azeer_id": message_id,
		"contact_id": cstr(payload.get("contact_id") or ""),
		"status": "Sent" if direction == "Outgoing" else "Received",
	}
	if name:
		frappe.db.set_value("Azeer Message", name, values, update_modified=True)
		doc = frappe.get_doc("Azeer Message", name)
		from azeer_whatsapp.invoice import sync_azeer_status_to_invoice

		sync_azeer_status_to_invoice(doc)
		return

	if direction == "Incoming":
		doc = frappe.get_doc(
			{
				"doctype": "Azeer Message",
				"label": payload.get("contact_name") or "Incoming",
				**values,
			}
		)
		doc.flags.ignore_permissions = True
		# skip send_outgoing
		doc.type = "Incoming"
		doc.insert(ignore_permissions=True)


def _update_status(payload: dict):
	status = cstr(payload.get("status") or payload.get("message_status") or "")
	wamid = cstr(payload.get("id") or payload.get("message_id") or payload.get("wamid") or "")
	if not wamid:
		return
	name = frappe.db.get_value("Azeer Message", {"message_id": wamid}, "name")
	if not name:
		name = frappe.db.get_value("Azeer Message", {"azeer_id": cstr(payload.get("message_id"))}, "name")
	if not name:
		return
	frappe.db.set_value("Azeer Message", name, "status", status or "Sent")
	doc = frappe.get_doc("Azeer Message", name)
	from azeer_whatsapp.invoice import sync_azeer_status_to_invoice

	sync_azeer_status_to_invoice(doc)


def _mark_template_approved(payload: dict):
	template_id = cstr(
		payload.get("template_id") or payload.get("name") or payload.get("template") or ""
	)
	if not template_id:
		return
	name = frappe.db.get_value("Azeer Template", {"template_id": template_id}, "name")
	if name:
		frappe.db.set_value("Azeer Template", name, "status", "approved")

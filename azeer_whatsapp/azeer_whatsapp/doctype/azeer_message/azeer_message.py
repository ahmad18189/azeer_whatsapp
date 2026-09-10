# Copyright (c) 2026, Rawabit

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr

from azeer_whatsapp.api.client import send_message
from azeer_whatsapp.utils import normalize_saudi_whatsapp_number


def dump_body_params(value):
	if isinstance(value, (list, dict)):
		return json.dumps(value, ensure_ascii=False)
	return value


def _as_param_list(value):
	if not value:
		return []
	if isinstance(value, str):
		try:
			value = json.loads(value)
		except Exception:
			return [value]
	if isinstance(value, dict):
		value = value.get("values") or value.get("params") or list(value.values())
	if isinstance(value, list):
		return value
	return [value]


class AzeerMessage(Document):
	def __init__(self, *args, **kwargs):
		if isinstance(kwargs.get("body_params"), list):
			kwargs["body_params"] = dump_body_params(kwargs["body_params"])
		super().__init__(*args, **kwargs)

	def before_insert(self):
		if self.type == "Outgoing":
			self.send_outgoing()

	def send_outgoing(self):
		if self.to:
			self.to = normalize_saudi_whatsapp_number(self.to) or self.to

		payload = {"to": self.to, "type": self.content_type}
		if self.content_type == "template":
			payload["type"] = "template"
			template = frappe.get_doc("Azeer Template", self.template)
			argument = {}
			header_url = self.header_url or self.attach
			if header_url and cstr(template.header_type).upper() in ("DOCUMENT", "IMAGE", "VIDEO"):
				argument["HEADER"] = [header_url]
			params = _as_param_list(self.body_params)
			if params:
				argument["BODY"] = [cstr(v) for v in params]
			payload["template"] = {
				"template_id": template.template_id,
				"language": template.language or "ar",
			}
			if argument:
				payload["template"]["argument"] = argument
		elif self.content_type == "text":
			payload["text"] = {"body": self.body or "", "preview_url": False}
		elif self.content_type == "document":
			payload["document"] = {
				"link": self.attach or self.header_url,
				"filename": (self.label or "document") + ".pdf",
			}
			if self.caption:
				payload["document"]["caption"] = self.caption
		elif self.content_type == "image":
			payload["image"] = {"link": self.attach or self.header_url}
			if self.caption:
				payload["image"]["caption"] = self.caption
		else:
			frappe.throw(_("Unsupported content type: {0}").format(self.content_type))

		self.request_json = payload
		try:
			response = send_message(payload, create_contact=True)
			self.response_json = response
			data = response.get("data") or {}
			self.azeer_id = cstr(data.get("id") or "")
			self.message_id = cstr(data.get("message_id") or "")
			self.contact_id = cstr(data.get("contact_id") or "")
			if not response.get("success", True) and response.get("message"):
				self.status = "Failed"
				self.error = cstr(response.get("message"))[:500]
				frappe.throw(self.error)
			self.status = self.status or "Sent"
			self.error = ""
		except Exception as exc:
			self.status = "Failed"
			self.error = cstr(exc)[:500]
			raise

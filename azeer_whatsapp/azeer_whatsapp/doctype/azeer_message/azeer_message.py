# Copyright (c) 2026, Rawabit

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr

from azeer_whatsapp.api.client import send_message
from azeer_whatsapp.utils import normalize_saudi_whatsapp_number


class AzeerMessage(Document):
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
			params = self.body_params
			if isinstance(params, str):
				params = json.loads(params) if params else []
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

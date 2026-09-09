# Copyright (c) 2026, Rawabit

import frappe
from frappe.model.document import Document


class AzeerSettings(Document):
	def before_save(self):
		from azeer_whatsapp.utils import get_public_site_url

		self.webhook_url = (
			get_public_site_url() + "/api/method/azeer_whatsapp.api.webhook.webhook"
		)
		if not self.webhook_secure_token:
			self.webhook_secure_token = frappe.generate_hash(length=24)
		if not self.base_url:
			self.base_url = "https://api.mottasl.ai/v1"

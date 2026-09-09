# Copyright (c) 2026, Rawabit

import frappe

from azeer_whatsapp.utils import get_public_site_url


def ensure_defaults():
	"""Fill webhook URL and a random secure token if missing. Never writes the API token."""
	if not frappe.db.exists("DocType", "Azeer Settings"):
		return
	doc = frappe.get_single("Azeer Settings")
	changed = False
	if not doc.base_url:
		doc.base_url = "https://api.mottasl.ai/v1"
		changed = True
	expected_url = get_public_site_url() + "/api/method/azeer_whatsapp.api.webhook.webhook"
	if doc.webhook_url != expected_url:
		doc.webhook_url = expected_url
		changed = True
	if not doc.webhook_secure_token:
		doc.webhook_secure_token = frappe.generate_hash(length=24)
		changed = True
	if changed:
		doc.save(ignore_permissions=True)

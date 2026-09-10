# Copyright (c) 2026, Rawabit

from __future__ import annotations

import re

from frappe.utils import cstr

DEFAULT_BASE_URL = "https://api.mottasl.ai/v1"


def get_public_site_url() -> str:
	import frappe

	url = cstr(frappe.utils.get_url()).rstrip("/")
	if url.startswith("http://") and "localhost" not in url and "127.0.0.1" not in url:
		url = "https://" + url[len("http://") :]
	return url


def normalize_saudi_whatsapp_number(raw: str | None) -> str:
	"""Return digits with country code, no plus. Default country 966."""
	if not raw:
		return ""

	text = cstr(raw).strip()
	text = re.split(r"[,;/]|[\n]", text)[0].strip()
	text = text.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")

	if text.startswith("00"):
		text = text[2:]
	if text.startswith("+"):
		text = text[1:]

	digits = re.sub(r"\D", "", text)
	if not digits:
		return ""

	if digits.startswith("966"):
		return digits
	if digits.startswith("0") and len(digits) == 10:
		return "966" + digits[1:]
	if len(digits) == 9 and digits.startswith("5"):
		return "966" + digits
	return digits


def require_whatsapp_number(raw: str | None) -> str:
	"""Normalize and require a usable WhatsApp number."""
	import frappe
	from frappe import _

	mobile = normalize_saudi_whatsapp_number(raw)
	if len(mobile) < 11:
		frappe.throw(_("WhatsApp number is required (05… or 9665…)."))
	return mobile

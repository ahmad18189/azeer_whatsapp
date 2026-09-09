# Copyright (c) 2026, Rawabit

from __future__ import annotations

import json

import frappe
import requests
from frappe import _
from frappe.utils import cstr

from azeer_whatsapp.utils import DEFAULT_BASE_URL


class AzeerAPIError(Exception):
	pass


def get_settings():
	return frappe.get_single("Azeer Settings")


def get_token() -> str:
	settings = get_settings()
	token = settings.get_password("api_token") if settings.api_token else None
	if not token:
		frappe.throw(_("Set Azeer Settings API Token first."))
	return token


def request(method: str, path: str, json_body=None, params=None, timeout: int = 60):
	settings = get_settings()
	if not settings.enabled:
		frappe.throw(_("Azeer WhatsApp is disabled. Enable it in Azeer Settings."))

	base = (settings.base_url or DEFAULT_BASE_URL).rstrip("/")
	url = f"{base}/{path.lstrip('/')}"
	headers = {
		"Authorization": f"Bearer {get_token()}",
		"Content-Type": "application/json",
		"Accept": "application/json",
	}
	response = requests.request(
		method,
		url,
		headers=headers,
		json=json_body,
		params=params,
		timeout=timeout,
	)
	try:
		data = response.json()
	except Exception:
		data = {"success": False, "message": response.text[:1000], "status_code": response.status_code}

	if response.status_code >= 400:
		message = cstr(data.get("message") or data.get("error") or response.text)[:500]
		details = data.get("details") or data.get("error_type") or ""
		if isinstance(details, (dict, list)):
			details = json.dumps(details, ensure_ascii=False)[:300]
		if details:
			message = f"{message} ({details})"
		raise AzeerAPIError(message or f"Azeer HTTP {response.status_code}")

	if isinstance(data, dict) and data.get("success") is False:
		raise AzeerAPIError(cstr(data.get("message") or data.get("error") or "Azeer request failed"))

	return data


def list_templates() -> list:
	data = request("GET", "/partner/templates")
	rows = data.get("data") if isinstance(data, dict) else data
	if rows is None:
		return []
	if isinstance(rows, dict):
		# some APIs nest templates
		for key in ("templates", "items", "records"):
			if isinstance(rows.get(key), list):
				return rows[key]
		return [rows]
	return list(rows)


def send_message(payload: dict, create_contact: bool = True) -> dict:
	params = {"create": "true"} if create_contact else None
	return request("POST", "/message/send", json_body=payload, params=params)


def _webhook_payload(event: str, name: str, description: str) -> dict:
	settings = get_settings()
	return {
		"name": name,
		"description": description,
		"url": settings.webhook_url,
		"event": event,
		"securetoken": settings.webhook_secure_token,
		"policy": "simple",
		"enabled": True,
	}


def extract_webhook_rows(data) -> list:
	if isinstance(data, list):
		return [row for row in data if isinstance(row, dict)]
	if not isinstance(data, dict):
		return []
	inner = data.get("data") if isinstance(data.get("data"), (dict, list)) else data
	if isinstance(inner, list):
		return [row for row in inner if isinstance(row, dict)]
	if isinstance(inner, dict):
		for key in ("core_webhook", "webhooks", "items", "records", "response"):
			val = inner.get(key)
			if isinstance(val, list):
				return [row for row in val if isinstance(row, dict)]
			if isinstance(val, dict) and (val.get("id") or val.get("event")):
				return [val]
	return []


def list_webhooks() -> list:
	try:
		data = request("GET", "/webhook/")
	except AzeerAPIError:
		data = request("GET", "/webhook")
	return extract_webhook_rows(data)


def create_webhook(event: str, name: str, description: str) -> dict:
	return request("POST", "/webhook", json_body=_webhook_payload(event, name, description))


def update_webhook(webhook_id: str, event: str, name: str, description: str) -> dict:
	body = _webhook_payload(event, name, description)
	return request("PUT", f"/webhook/{webhook_id}", json_body=body)


def dump_json(value) -> str:
	return json.dumps(value, ensure_ascii=False, default=str)

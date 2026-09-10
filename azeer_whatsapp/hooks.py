app_name = "azeer_whatsapp"
app_title = "Azeer WhatsApp"
app_publisher = "Rawabit"
app_description = "WhatsApp sending via Azeer (Mottasl) API"
app_email = "ahmad18189@gmail.com"
app_license = "mit"

required_apps = ["frappe"]

doc_events = {
	"Azeer Message": {
		"after_insert": "azeer_whatsapp.invoice.sync_azeer_status_to_invoice",
		"on_update": "azeer_whatsapp.invoice.sync_azeer_status_to_invoice",
	}
}

doctype_js = {
	"Azeer Settings": "public/js/azeer_settings.js",
	"Sales Invoice": "public/js/sales_invoice.js",
}

doctype_list_js = {
	"Azeer Template": "public/js/azeer_template_list.js",
}

after_migrate = ["azeer_whatsapp.setup.ensure_defaults"]

frappe.ui.form.on("Azeer Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Test Connection"), () => {
			frappe.call({
				method: "azeer_whatsapp.api.actions.test_connection",
				freeze: true,
				callback(r) {
					const d = r.message || {};
					frappe.msgprint({
						title: __("Azeer"),
						indicator: "green",
						message: __("Connected. Templates: {0}", [d.template_count || 0]),
					});
				},
			});
		});
		frm.add_custom_button(__("Sync Templates"), () => {
			frappe.call({
				method: "azeer_whatsapp.api.actions.sync_templates",
				freeze: true,
				freeze_message: __("Syncing templates from Azeer..."),
				callback(r) {
					const d = r.message || {};
					frappe.msgprint({
						title: __("Sync complete"),
						indicator: "green",
						message: __("Created {0}, updated {1}, total {2}", [
							d.created || 0,
							d.updated || 0,
							d.count || 0,
						]),
					});
				},
			});
		});
		frm.add_custom_button(__("Register Webhooks"), () => {
			frappe.call({
				method: "azeer_whatsapp.api.actions.register_webhooks",
				freeze: true,
				callback(r) {
					const d = r.message || {};
					let msg = __("Webhook URL: {0}", [d.webhook_url || ""]);
					const notes = d.notes || [];
					if (notes.length) {
						msg += "<br>" + notes.join("<br>");
					}
					if (d.errors && d.errors.length) {
						msg += "<br>" + d.errors.join("<br>");
					}
					frappe.msgprint({
						title: __("Webhooks"),
						indicator: d.errors && d.errors.length ? "orange" : "green",
						message: msg,
					});
					frm.reload_doc();
				},
			});
		});
	},
});

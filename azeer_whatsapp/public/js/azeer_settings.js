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
		frm.add_custom_button(__("Send Test Invoice"), () => {
			open_test_invoice_dialog();
		});
	},
});

function open_test_invoice_dialog() {
	const dialog = new frappe.ui.Dialog({
		title: __("Send Test Invoice"),
		fields: [
			{
				fieldtype: "Link",
				fieldname: "invoice",
				label: __("Sales Invoice"),
				options: "Sales Invoice",
				reqd: 1,
				get_query() {
					return { filters: { docstatus: 1 } };
				},
				onchange() {
					const name = dialog.get_value("invoice");
					if (!name) {
						dialog.set_value("customer", "");
						dialog.set_value("mobile", "");
						return;
					}
					frappe.call({
						method: "azeer_whatsapp.invoice.get_sales_invoice_preview",
						args: { name },
						callback(r) {
							const p = r.message || {};
							dialog.set_value("customer", p.customer_name || p.customer || "");
							dialog.set_value("mobile", p.mobile || "");
						},
					});
				},
			},
			{
				fieldtype: "Data",
				fieldname: "customer",
				label: __("Customer"),
				read_only: 1,
			},
			{
				fieldtype: "Data",
				fieldname: "mobile",
				label: __("WhatsApp Number"),
				reqd: 1,
				description: __("Required. Use 05xxxxxxxx or 9665xxxxxxxx."),
			},
		],
		primary_action_label: __("Send"),
		primary_action(values) {
			if (!values.invoice) {
				frappe.msgprint(__("Select a Sales Invoice."));
				return;
			}
			if (!values.mobile) {
				frappe.msgprint({
					title: __("WhatsApp Number"),
					indicator: "red",
					message: __("WhatsApp number is required."),
				});
				return;
			}
			dialog.hide();
			frappe.call({
				method: "azeer_whatsapp.invoice.send_sales_invoice",
				args: { name: values.invoice, to: values.mobile },
				freeze: true,
				freeze_message: __("Sending invoice on WhatsApp..."),
				callback(r) {
					const d = r.message || {};
					frappe.msgprint({
						title: __("Test send"),
						indicator: "green",
						message: __("WhatsApp message {0} ({1}) to {2}", [
							d.message || "",
							d.status || "Sent",
							d.to || values.mobile,
						]),
					});
				},
			});
		},
	});
	dialog.show();
}

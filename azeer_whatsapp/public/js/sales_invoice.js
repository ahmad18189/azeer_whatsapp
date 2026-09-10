frappe.ui.form.on("Sales Invoice", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.docstatus !== 1) {
			return;
		}
		frm.add_custom_button(__("إرسال عبر واتساب"), () => {
			azeer_open_invoice_send_dialog(frm.doc.name, () => frm.reload_doc());
		});
	},
});

function azeer_open_invoice_send_dialog(invoice_name, after_send) {
	frappe.call({
		method: "azeer_whatsapp.invoice.get_sales_invoice_preview",
		args: { name: invoice_name },
		freeze: true,
		callback(r) {
			const p = r.message || {};
			if (p.docstatus !== 1) {
				frappe.msgprint({
					title: __("Submit the invoice"),
					indicator: "orange",
					message: __("Submit the Sales Invoice before sending it on WhatsApp."),
				});
				return;
			}

			const amount = [format_number(p.grand_total, null, 2), p.currency || ""]
				.filter(Boolean)
				.join(" ");
			const dialog = new frappe.ui.Dialog({
				title: __("إرسال عبر واتساب"),
				fields: [
					{
						fieldtype: "HTML",
						fieldname: "setup_html",
						hidden: !(p.setup_errors && p.setup_errors.length),
					},
					{
						fieldtype: "Data",
						fieldname: "invoice",
						label: __("Invoice"),
						read_only: 1,
						default: p.name,
					},
					{
						fieldtype: "Data",
						fieldname: "customer",
						label: __("Customer"),
						read_only: 1,
						default: p.customer_name || p.customer || "",
					},
					{
						fieldtype: "Data",
						fieldname: "amount",
						label: __("Amount"),
						read_only: 1,
						default: amount,
					},
					{
						fieldtype: "Data",
						fieldname: "mobile",
						label: __("WhatsApp Number"),
						reqd: 1,
						default: p.mobile || "",
						description: __("Required. Use 05xxxxxxxx or 9665xxxxxxxx."),
					},
				],
				primary_action_label: __("Send"),
				primary_action(values) {
					if (!values.mobile) {
						frappe.msgprint({
							title: __("WhatsApp Number"),
							indicator: "red",
							message: __("WhatsApp number is required."),
						});
						return;
					}
					if (p.setup_errors && p.setup_errors.length) {
						frappe.msgprint({
							title: __("WhatsApp is not configured"),
							indicator: "orange",
							message: p.setup_errors.join("<br>"),
						});
						return;
					}
					dialog.hide();
					frappe.call({
						method: "azeer_whatsapp.invoice.send_sales_invoice",
						args: { name: invoice_name, to: values.mobile },
						freeze: true,
						freeze_message: __("Sending invoice on WhatsApp..."),
						callback(res) {
							const d = res.message || {};
							frappe.show_alert({
								message: __("WhatsApp message {0} ({1}) to {2}", [
									d.message || "",
									d.status || "Sent",
									d.to || values.mobile,
								]),
								indicator: "green",
							});
							if (after_send) {
								after_send(d);
							}
						},
					});
				},
			});

			if (p.setup_errors && p.setup_errors.length) {
				dialog.fields_dict.setup_html.$wrapper.html(
					`<div class="alert alert-warning">${p.setup_errors
						.map((e) => frappe.utils.escape_html(e))
						.join("<br>")}</div>`
				);
			}
			dialog.show();
			dialog.set_df_property("mobile", "reqd", 1);
		},
	});
}

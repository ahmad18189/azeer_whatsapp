frappe.pages["azeer-whatsapp-help"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Azeer WhatsApp Guide"),
		single_column: true,
	});

	page.set_primary_action(__("Azeer Settings"), () => {
		frappe.set_route("Form", "Azeer Settings");
	});
	page.add_inner_button(__("Sync Templates"), () => call_action("sync_templates"));
	page.add_inner_button(__("Test Connection"), () => call_action("test_connection"));
	if (frappe.user.has_role("System Manager")) {
		page.add_inner_button(__("Register Webhooks"), () => call_action("register_webhooks"));
	}

	$(frappe.render_template("azeer_whatsapp_help", {})).appendTo(page.body.addClass("no-border"));
	load_status();
};

function call_action(method) {
	const titles = {
		sync_templates: __("Sync complete"),
		test_connection: __("Azeer"),
		register_webhooks: __("Webhooks"),
	};
	frappe.call({
		method: `azeer_whatsapp.api.actions.${method}`,
		freeze: true,
		callback(r) {
			const d = r.message || {};
			let message = "";
			if (method === "sync_templates") {
				message = __("Created {0}, updated {1}, total {2}", [
					d.created || 0,
					d.updated || 0,
					d.count || 0,
				]);
			} else if (method === "test_connection") {
				message = __("Connected. Templates: {0}", [d.template_count || 0]);
			} else {
				message = __("Webhook URL: {0}", [d.webhook_url || ""]);
				if (d.notes && d.notes.length) {
					message += "<br>" + d.notes.join("<br>");
				}
				if (d.errors && d.errors.length) {
					message += "<br>" + d.errors.join("<br>");
				}
			}
			frappe.msgprint({
				title: titles[method],
				indicator: d.errors && d.errors.length ? "orange" : "green",
				message,
			});
			load_status();
		},
	});
}

function load_status() {
	frappe.call({
		method: "azeer_whatsapp.api.actions.get_help_status",
		callback(r) {
			const d = r.message || {};
			const setup = d.setup || {};
			const $status = $(".azeer-help-status");
			if (!$status.length) {
				return;
			}

			const errors = setup.errors || [];
			const indicator = setup.ok ? "green" : "orange";
			const rows = [
				["Enabled", d.enabled ? __("Yes") : __("No")],
				["API Token", d.token_set ? __("Set") : __("Missing")],
				["Base URL", frappe.utils.escape_html(d.base_url || "")],
				["Default invoice template", frappe.utils.escape_html(d.default_invoice_template || "—")],
				["Resolved template", frappe.utils.escape_html(setup.template || "—")],
				["Webhook URL", frappe.utils.escape_html(d.webhook_url || "")],
			];

			let html = `<div class="indicator-pill ${indicator} mb-3">${
				setup.ok ? __("Ready to send invoices") : __("Setup incomplete")
			}</div>`;
			html += `<table class="table table-bordered"><tbody>`;
			for (const [label, value] of rows) {
				html += `<tr><th style="width:240px">${__(label)}</th><td>${value}</td></tr>`;
			}
			html += `</tbody></table>`;

			if (errors.length) {
				html += `<div class="alert alert-warning">${errors
					.map((e) => frappe.utils.escape_html(e))
					.join("<br>")}</div>`;
			}

			const templates = d.templates || [];
			html += `<h5>${__("Synced templates")}</h5>`;
			if (!templates.length) {
				html += `<p class="text-muted">${__("No templates yet. Create them in Azeer, then Sync Templates.")}</p>`;
			} else {
				html += `<table class="table table-bordered"><thead><tr>
					<th>${__("Name")}</th><th>${__("ID")}</th><th>${__("Language")}</th>
					<th>${__("Status")}</th><th>${__("Header")}</th></tr></thead><tbody>`;
				for (const t of templates) {
					html += `<tr>
						<td><a href="/app/azeer-template/${encodeURIComponent(t.name)}">${frappe.utils.escape_html(
							t.name
						)}</a></td>
						<td>${frappe.utils.escape_html(t.template_id || "")}</td>
						<td>${frappe.utils.escape_html(t.language || "")}</td>
						<td>${frappe.utils.escape_html(t.status || "")}</td>
						<td>${frappe.utils.escape_html(t.header_type || "")}</td>
					</tr>`;
				}
				html += `</tbody></table>`;
			}

			if (d.webhook_ids) {
				html += `<h5>${__("Registered webhooks")}</h5><pre>${frappe.utils.escape_html(
					d.webhook_ids
				)}</pre>`;
			}

			$status.html(html);
		},
	});
}

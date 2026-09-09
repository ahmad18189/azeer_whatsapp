frappe.listview_settings["Azeer Template"] = {
	onload(listview) {
		listview.page.add_inner_button(__("Sync from Azeer"), () => {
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
					listview.refresh();
				},
			});
		});
	},
};

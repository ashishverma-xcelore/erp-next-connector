frappe.ui.form.on("Exei Settings", {
	refresh(frm) {
		const connected = frm.doc.status === "Connected";
		const waiting = frm.doc.status === "Waiting for owner" && frm.doc.claim_url;

		if (waiting) {
			frm.set_intro(
				__("Almost done. Open the <a href='{0}' target='_blank' rel='noopener'>claim link</a> while signed in to Exei to connect this store. The app already created its API user and keys; nothing is sent until you do.", [frm.doc.claim_url]),
				"orange"
			);
			frm.add_custom_button(__("Check now"), () =>
				frappe.call({ method: "exei_connector.api.check_claim_now", freeze: true, callback: () => frm.reload_doc() })
			);
			frm.add_custom_button(__("Get a new link"), () =>
				frappe.call({ method: "exei_connector.api.new_claim_link", freeze: true, callback: () => frm.reload_doc() })
			);
		} else {
			frm.set_intro(
				connected
					? __("Connected to Exei as {0}. Changes are sent every minute.", [frm.doc.connection_id])
					: __("Click <b>Connect Exei</b> and paste the pairing code from your Exei dashboard, or <b>Get a claim link</b>. The app creates the API user and keys for you."),
				connected ? "green" : "blue"
			);
			if (!connected) {
				frm.add_custom_button(__("Get a claim link"), () =>
					frappe.call({ method: "exei_connector.api.new_claim_link", freeze: true, callback: () => frm.reload_doc() })
				);
			}
		}

		if (frm.doc.onboarding_url && !connected) {
			frm.add_custom_button(__("Open Exei"), () => window.location.assign(frm.doc.onboarding_url));
		}

		frm.add_custom_button(connected ? __("Reconnect") : __("Connect Exei"), () => open_connect_dialog(frm)).addClass(
			"btn-primary"
		);

		if (connected) {
			frm.add_custom_button(__("Send pending now"), () =>
				frappe.call({
					method: "exei_connector.api.flush_now",
					freeze: true,
					callback: (r) => {
						const m = r.message || {};
						frappe.show_alert({ message: __("Sent {0}, pending {1}", [m.sent || 0, m.pending || 0]), indicator: "green" });
						frm.reload_doc();
					},
				})
			);
			frm.add_custom_button(__("Test Exei"), () =>
				frappe.call({
					method: "exei_connector.api.test_connection",
					callback: (r) =>
						frappe.msgprint(
							r.message && r.message.reachable
								? __("Exei is reachable.")
								: __("Exei is not reachable: {0}", [(r.message && r.message.error) || ""])
						),
				})
			);
			frm.add_custom_button(__("Disconnect"), () =>
				frappe.confirm(__("Stop sending data to Exei and revoke its key?"), () =>
					frappe.call({ method: "exei_connector.api.disconnect", freeze: true, callback: () => frm.reload_doc() })
				)
			);
		}
	},
});

function open_connect_dialog(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Connect Exei"),
		fields: [
			{
				fieldname: "exei_url",
				fieldtype: "Data",
				label: __("Exei URL"),
				reqd: 1,
				default: frm.doc.exei_url || "https://api.exei.ai",
			},
			{
				fieldname: "pairing_code",
				fieldtype: "Data",
				label: __("Pairing code"),
				reqd: 1,
				description: __("From your Exei dashboard, like EXEI-7K2M-9QXD. Valid for 15 minutes."),
			},
			{
				fieldname: "import_since",
				fieldtype: "Date",
				label: __("Import history from"),
				description: __("Leave empty to import everything."),
			},
		],
		primary_action_label: __("Connect"),
		primary_action(values) {
			frappe.call({
				method: "exei_connector.api.connect",
				args: values,
				freeze: true,
				freeze_message: __("Connecting to Exei…"),
				callback(r) {
					d.hide();
					const m = r.message || {};
					frappe.msgprint({
						title: __("Connected"),
						indicator: "green",
						message: __("Connected as <b>{0}</b>. Exei is importing {1} kinds of documents; new changes are sent every minute.", [
							m.connection_id,
							m.importing,
						]),
					});
					frm.reload_doc();
				},
			});
		},
	});
	d.show();
}

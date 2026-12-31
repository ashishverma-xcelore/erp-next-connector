frappe.ui.form.on("Exei Settings", {
	refresh(frm) {
		const connected = frm.doc.status === "Connected";
		const waiting = frm.doc.status === "Waiting for owner" && frm.doc.claim_url;

		if (waiting) {
			frm.set_intro(
				__("Almost done. Open the <a href='{0}' target='_blank' rel='noopener'>claim link</a> while signed in to Exei to connect this store. The app already created its API user and keys; nothing is sent until you do.", [frappe.utils.escape_html(frm.doc.claim_url)]),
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
					? __("Connected to Exei as {0}. Changes are sent every minute.", [frappe.utils.escape_html(frm.doc.connection_id)])
					: __("This store is not connected to Exei. Click <b>Connect to Exei</b> to try again."),
				connected ? "green" : "blue"
			);
			if (!connected) {
				frm.add_custom_button(__("Connect to Exei"), () => connect_to_exei(frm)).addClass("btn-primary");
			}
		}
	},
});

function connect_to_exei(frm) {
	frappe.call({
		method: "exei_connector.api.new_claim_link",
		freeze: true,
		freeze_message: __("Connecting to Exei…"),
		callback(r) {
			frappe.msgprint(frappe.utils.escape_html((r.message && r.message.message) || ""));
			frm.reload_doc();
		},
	});
}

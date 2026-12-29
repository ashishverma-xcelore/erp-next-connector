// After install, open Exei in a new tab once, the first time an administrator loads the desk.
$(document).on("app_ready", () => {
	if (!frappe.user.has_role("System Manager")) return;
	frappe.call({
		method: "exei_connector.api.take_onboarding_url",
		callback: (r) => {
			if (r.message) open_exei_tab(r.message);
		},
	});
});

function open_exei_tab(url) {
	const open = () => {
		const tab = window.open(url, "_blank");
		if (tab) tab.opener = null;
		return tab;
	};
	if (open()) return;
	// Browsers block a new tab that no click asked for, so ask for the click
	const dialog = new frappe.ui.Dialog({
		title: __("Exei is ready"),
		primary_action_label: __("Open Exei"),
		primary_action() {
			open();
			dialog.hide();
		},
	});
	dialog.$body.text(__("Your store is connected to Exei. Open Exei in a new tab to set up your AI agent."));
	dialog.show();
}

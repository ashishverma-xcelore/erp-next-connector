// After install, take the administrator to Exei once, as a Shopify app install does.
$(document).on("app_ready", () => {
	if (!frappe.user.has_role("System Manager")) return;
	frappe.call({
		method: "exei_connector.api.take_onboarding_url",
		callback: (r) => {
			if (r.message) window.location.assign(r.message);
		},
	});
});

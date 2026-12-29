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
	show_ready_dialog(open);
}

function show_ready_dialog(open) {
	const dialog = new frappe.ui.Dialog({ title: __("Exei Connector") });
	const steps = [
		[__("Store connected"), __("Exei can now read your products, stock and orders."), true],
		[__("Set up your AI agent"), __("Choose its name, greeting and look in Exei.")],
		[__("Go live"), __("Add the chat to your website and start answering customers.")],
	];
	const step = ([title, text, done], index) => `
		<li style="display:flex;gap:12px;align-items:flex-start;margin-bottom:14px">
			<span aria-hidden="true" style="flex:none;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:600;${
				done ? "background:#16a34a;color:#fff" : "border:2px solid var(--border-color);color:var(--text-muted)"
			}">${done ? "✓" : index + 1}</span>
			<span>
				<span style="display:block;font-weight:600;color:var(--heading-color)">${title}</span>
				<span style="display:block;color:var(--text-muted)">${text}</span>
			</span>
		</li>`;

	dialog.$body.html(`
		<div style="text-align:center;padding:8px 0 20px">
			<img src="/assets/exei_connector/images/exei-logo.svg" alt="Exei" style="width:72px;height:72px;border-radius:18px;box-shadow:0 8px 24px rgba(0,0,0,0.18)">
			<h3 style="margin:16px 0 4px;color:var(--heading-color)">${__("Your store is connected")} 🎉</h3>
			<p style="margin:0;color:var(--text-muted)">${__("One step left: set up your AI agent in Exei.")}</p>
		</div>
		<ol style="list-style:none;margin:0 0 6px;padding:16px 16px 2px;border:1px solid var(--border-color);border-radius:12px;background:var(--subtle-fg)">
			${steps.map(step).join("")}
		</ol>
		<button type="button" class="btn btn-primary btn-md exei-open" style="width:100%;margin-top:14px;padding:10px;font-weight:600">
			${__("Open Exei")} →
		</button>
		<p style="margin:10px 0 0;text-align:center;font-size:12px;color:var(--text-muted)">
			${__("Opens in a new tab. You can also open it later from the Exei Connector menu.")}
		</p>
	`);
	dialog.$body.find(".exei-open").on("click", () => {
		open();
		dialog.hide();
	});
	dialog.show();
}

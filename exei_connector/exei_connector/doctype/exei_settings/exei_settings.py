import frappe
from frappe.model.document import Document


class ExeiSettings(Document):
    def validate(self):
        if self.exei_url:
            self.exei_url = self.exei_url.strip().rstrip("/")
        self.pending_events = frappe.db.count("Exei Outbox", {"status": "Pending"})

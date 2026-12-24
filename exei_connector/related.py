"""What else a submitted or cancelled document changes. No Frappe import, so it is unit-tested on its own.

ERPNext writes stock levels and the status of linked documents straight to the database, which fires no
document event. Without this they would only reach Exei at its next poll.
"""

# Only these events move stock or a linked document's status.
POSTING_EVENTS = ("on_submit", "on_cancel", "on_update_after_submit")

_ITEM_LINKS = {
    "against_sales_order": "Sales Order",
    "sales_order": "Sales Order",
    "against_sales_invoice": "Sales Invoice",
    "purchase_order": "Purchase Order",
    "purchase_receipt": "Purchase Receipt",
}
_WAREHOUSE_FIELDS = ("warehouse", "s_warehouse", "t_warehouse")


def linked_documents(doctype: str, items: list, references: list) -> set:
    """(doctype, name) of the documents whose status this one changes."""
    found = set()
    for row in items:
        for field, target in _ITEM_LINKS.items():
            if row.get(field) and target != doctype:
                found.add((target, row.get(field)))
        if doctype == "Sales Order" and row.get("prevdoc_docname"):
            found.add(("Quotation", row.get("prevdoc_docname")))
    for ref in references:
        if ref.get("reference_doctype") and ref.get("reference_name"):
            found.add((ref.get("reference_doctype"), ref.get("reference_name")))
    return found


def stock_locations(items: list) -> set:
    """(item_code, warehouse) pairs whose stock level this document may have moved."""
    return {(row.get("item_code"), row.get(field)) for row in items for field in _WAREHOUSE_FIELDS if row.get("item_code") and row.get(field)}


def newest_per_document(rows: list) -> list:
    """(newest row, names of every row for that document) from outbox rows ordered oldest first."""
    groups = {}
    for row in rows:
        groups.setdefault((row["ref_doctype"], row["ref_name"]), []).append(row)
    return [(group[-1], [r["name"] for r in group]) for group in groups.values()]

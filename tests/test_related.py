import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from exei_connector.related import linked_documents, newest_per_document, stock_locations  # noqa: E402


class RelatedTests(unittest.TestCase):
    def test_delivery_note_touches_its_sales_order_and_stock(self):
        items = [{"item_code": "A", "warehouse": "Main", "against_sales_order": "SO-1"}]
        self.assertEqual(linked_documents("Delivery Note", items, []), {("Sales Order", "SO-1")})
        self.assertEqual(stock_locations(items), {("A", "Main")})

    def test_payment_touches_what_it_pays(self):
        refs = [{"reference_doctype": "Sales Invoice", "reference_name": "SI-1"}]
        self.assertEqual(linked_documents("Payment Entry", [], refs), {("Sales Invoice", "SI-1")})

    def test_order_from_a_quotation_touches_it(self):
        self.assertEqual(linked_documents("Sales Order", [{"prevdoc_docname": "QTN-1"}], []), {("Quotation", "QTN-1")})

    def test_stock_transfer_touches_both_warehouses(self):
        items = [{"item_code": "A", "s_warehouse": "Main", "t_warehouse": "Shop"}]
        self.assertEqual(stock_locations(items), {("A", "Main"), ("A", "Shop")})

    def test_a_document_is_sent_once_with_its_latest_event(self):
        rows = [{"name": n, "ref_doctype": "Item", "ref_name": ref, "event": ev} for n, ref, ev in [("1", "A", "on_update"), ("2", "B", "on_update"), ("3", "A", "on_trash")]]
        got = [(row["event"], names) for row, names in newest_per_document(rows)]
        self.assertEqual(got, [("on_trash", ["1", "3"]), ("on_update", ["2"])])


if __name__ == "__main__":
    unittest.main()

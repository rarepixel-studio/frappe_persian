"""Run under the Bench Python environment. No connected site required."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from frappe_persian import audit, precision
from frappe_persian.amounts import role


class TestRialCapacity(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(role("New Child", "custom_amount", "Currency"), "currency")
        self.assertEqual(role("Salary Slip", "base_total_in_words", "Data"), "words")
        self.assertEqual(role("Payment Entry Reference", "payment_term_outstanding", "Float"),
                         "amount_float")
        self.assertEqual(role("Supplier Scorecard Scoring Variable", "value", "Float"), "amount_float")
        self.assertEqual(role("Stock Ledger Entry", "actual_qty", "Float"), "other_float")
        self.assertEqual(role("GL Entry", "transaction_exchange_rate", "Float"), "other_float")
        self.assertIsNone(role("Invoice", "tax_rate", "Percent"))
        self.assertEqual(role("Currency", "smallest_currency_fraction_value", "Currency"),
                         "fraction_unit")

    @patch.object(audit, "frappe")
    def test_unreviewed_or_unmapped_fields_block_complete(self, f):
        f.db.sql.side_effect = [
            [("tabNew", "x", "decimal", 21, 9, None), ("tabNew", "old", "decimal", 21, 9, None)],
            [("New", "x", "Float", "app", 0, "X"), ("New", "y", "Currency", "app", 0, "Y")],
            [],
        ]
        with self.assertRaisesRegex(RuntimeError, r"Unclassified Float New.x.*Missing column New.y.*New.old"):
            audit.targets()

    @patch.object(precision, "frappe")
    @patch.object(precision, "get_definition")
    def test_only_declared_fields_can_change_scale(self, definition, f):
        definition.side_effect = lambda kind, precision, length: f"decimal({length},{precision})"
        f.db.sql.return_value = ()
        field = SimpleNamespace(fieldname="amount", fieldtype="Currency", length=0, precision="2")
        for dt, complete in (("Payment Reference", False), ("Unreviewed", True)):
            with self.assertRaises(RuntimeError):
                precision._numeric_target(dt, field, 9, complete)
        for dt, fields in precision.PRECISION_EXCEPTIONS.items():
            for name, places in fields.items():
                field.fieldname, field.precision = name, str(places)
                self.assertEqual(precision._numeric_target(dt, field, 9, True), {"length": 30})
                self.assertEqual(f.db.sql.call_args.args[1], (places,))
        self.assertEqual(f.db.sql.call_count, 12)

    @patch.object(precision, "frappe")
    @patch.object(precision, "make_property_setter")
    @patch.object(precision, "get_definition", return_value="decimal(30,2)")
    @patch.object(precision, "_columns", return_value={"amount": ("decimal", 21, 9, None)})
    def test_rounding_risk_stops_before_setters(self, columns, definition, setter, f):
        f.get_meta.return_value.get_field.return_value = SimpleNamespace(
            fieldname="amount", fieldtype="Currency", is_virtual=False, precision="2", length=0)
        f.db.sql.return_value = ((1,),)
        with self.assertRaisesRegex(RuntimeError, "Would round"):
            precision._apply({"Payment Reference": {"amount": "numeric"}})
        setter.assert_not_called()
        f.db.updatedb.assert_not_called()

    @patch.object(precision, "frappe")
    def test_profile_is_opt_in(self, f):
        f.conf = {}
        self.assertEqual(precision.selected_profile(), "ledger")
        f.conf["frappe_persian_rial_profile"] = "typo"
        with self.assertRaises(ValueError):
            precision.selected_profile()

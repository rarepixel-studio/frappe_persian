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

    @patch.object(precision, "get_definition")
    def test_precision_exceptions_are_specific(self, definition):
        definition.side_effect = lambda kind, precision, length: f"decimal({length},{precision})"
        field = SimpleNamespace(fieldname="amount", fieldtype="Currency", length=0, precision="2")
        with self.assertRaises(RuntimeError):
            precision._numeric_target("Payment Reference", field, 9, False)
        with self.assertRaises(RuntimeError):
            precision._numeric_target("Unreviewed", field, 9, True)
        self.assertEqual(precision._numeric_target("Payment Reference", field, 9, True),
                         {"precision": 9, "length": 30})
        field.precision = "3"
        with self.assertRaises(RuntimeError):
            precision._numeric_target("Payment Reference", field, 9, True)

    @patch.object(precision, "frappe")
    @patch.object(precision, "make_property_setter")
    @patch.object(precision, "_changes")
    def test_precision_review_precedes_any_setters(self, changes, setter, f):
        f.conf = {}
        changes.return_value = {"GL Entry": {"debit": {"length": 30}},
                                "Payment Reference": {"amount": {"precision": 9, "length": 30}}}
        with self.assertRaisesRegex(RuntimeError, "allow_precision_9"):
            precision._apply({})
        setter.assert_not_called()
        f.db.updatedb.assert_not_called()

    @patch.object(precision, "frappe")
    def test_profile_is_opt_in(self, f):
        f.conf = {}
        self.assertEqual(precision.selected_profile(), "ledger")
        f.conf["frappe_persian_rial_profile"] = "typo"
        with self.assertRaises(ValueError):
            precision.selected_profile()

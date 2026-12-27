"""Display tests. Run from Bench with env/bin/python -m unittest frappe_persian.test_rial."""
from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

from frappe_persian import rial


class RialDisplayTest(TestCase):
    def test_digits(self):
        layout = rial.NumberFormat.from_string("#,###.##")
        for value, expected in [
            ("1234000.00", "1,234,000"),
            (Decimal("-0.00000"), "0"),
            (-1234.0056, "-1,234.0056"),
            (1e-9, "0.000000001"),
            (Decimal("1234567890123.123456789"), "1,234,567,890,123.123456789"),
        ]:
            with self.subTest(value=value):
                self.assertEqual(rial._number(value, layout), expected)

    def test_separators(self):
        for pattern, expected in [("#,###", "1,234.5"), ("#.###,##", "1.234,5")]:
            self.assertEqual(rial._number("1234.50", rial.NumberFormat.from_string(pattern)), expected)

    @patch.object(rial, "frappe")
    @patch.object(rial, "get_number_format")
    def test_currency_scope(self, layout, frappe):
        layout.return_value = rial.NumberFormat.from_string("#,###.##")
        frappe.db.get_default.return_value = "IRR"

        def native(amount, precision=None, currency=None, format=None):
            if precision == 0:
                return "0 IRR" if currency else "0"
            return "unchanged"

        with patch.object(rial.data, "fmt_money", native), patch.object(
            rial.utils, "fmt_money", native
        ), patch.object(rial.formatters, "fmt_money", native):
            rial.apply()
            display = rial.utils.fmt_money
            rial.apply()
            self.assertIs(display, rial.formatters.fmt_money)
            self.assertEqual(display(1200, 2, "IRR"), "1,200 IRR")
            self.assertEqual(display(1200.025, 0, "IRR"), "1,200.025 IRR")
            self.assertEqual(display(1200.025), "1,200.025")
            self.assertEqual(display(1200, 2), "unchanged")
            self.assertEqual(display(1200, 2, "USD"), "unchanged")
            frappe.db.get_default.return_value = "USD"
            self.assertEqual(display(1200), "unchanged")

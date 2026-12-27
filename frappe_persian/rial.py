"""IRR display for Frappe document fields and print templates."""
from decimal import Decimal, InvalidOperation
from functools import wraps

import frappe
from frappe import utils
from frappe.locale import get_number_format
from frappe.utils import data, formatters
from frappe.utils.number_format import NumberFormat


def _number(amount, layout):
    try:
        value = Decimal(str(amount))
    except InvalidOperation:
        return None
    if not value.is_finite() or abs(value.as_tuple().exponent) > 100:
        return None
    whole, _, fraction = format(value.copy_abs(), "f").partition(".")
    fraction = fraction.rstrip("0")
    groups = [whole[-3:]]
    whole = whole[:-3]
    size = 2 if layout.string == "#,##,###.##" else 3
    while whole:
        groups.append(whole[-size:])
        whole = whole[:-size]
    text = layout.thousands_separator.join(reversed(groups))
    if fraction:
        separator = layout.decimal_separator or ("," if layout.thousands_separator == "." else ".")
        text += separator + fraction
    return "-" + text if value < 0 else text


def apply(*args, **kwargs):
    original = data.fmt_money
    if getattr(original, "_rial_display", False):
        return

    @wraps(original)
    def display(amount, precision=None, currency=None, format=None):
        # Standard report money/drcr macros omit the currency and symbol.
        # Quantity macros pass an explicit precision and must stay native.
        implicit = (currency is None and precision is None and format is None
                    and getattr(frappe.local, "db", None)
                    and frappe.db.get_default("currency") == "IRR")
        if currency == "IRR" or implicit:
            if amount in (None, ""):
                return original(amount, 0, currency, format)
            layout = NumberFormat.from_string(format) if format else get_number_format()
            text = _number(amount, layout)
            if text is not None:
                # Use Frappe's own symbol placement without rounding the amount.
                return original(0, 0, currency, format).replace("0", text, 1)
        return original(amount, precision, currency, format)

    display._rial_display = True
    # format_value and the Jinja helpers import their own references.
    data.fmt_money = utils.fmt_money = formatters.fmt_money = display

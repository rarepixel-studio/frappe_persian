"""Calendar compatibility and native rial storage. Never load business records."""
from inspect import signature

from frappe_persian import precision


def preflight():
    from erpnext.accounts.report import financial_statements as fs
    from erpnext_iran.overrides import report_periods as iran

    native = iran._original or fs.get_period_list
    if "split_on_fiscal_year" not in signature(native).parameters:
        raise RuntimeError("Review Jalali period compatibility with this ERPNext version.")
    precision.selected_doctypes()


def sync():
    preflight()
    precision.ensure_currency_fields(precision.selected_doctypes())

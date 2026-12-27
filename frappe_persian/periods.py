"""Adapt ERPNext Iran 0.1.6 to v16 without editing either dependency."""
from datetime import timedelta
from inspect import signature

import frappe
from erpnext_iran.overrides import report_periods as iran
from erpnext_iran.utils.jalali_periods import range_label, year_label
from erpnext_iran.utils.settings import get_settings


def _compatible_periods(original):
    # Iran caches and rebinds this callable in each report on every request.
    # Accept the additional ERPNext argument whether positional or named.
    native = signature(iran._original)

    def periods(*args, **kwargs):
        bound = native.bind(*args, **kwargs)
        bound.apply_defaults()
        params = bound.arguments
        split = params.pop("split_on_fiscal_year")
        if not split:
            return original(**params)
        result = iran._original(**params, split_on_fiscal_year=True)
        if not result or not get_settings().jalali_report_periods:
            return result
        if params["periodicity"] == "Yearly":
            for period in result:
                period.label = year_label(period.from_date, period.to_date)
            return result
        if params["ignore_fiscal_year"]:
            return original(**params)

        from erpnext.accounts.utils import get_fiscal_year
        from frappe.utils import getdate

        start, end = result[0].year_start_date, result[-1].year_end_date
        current = start
        output = []
        while current <= end:
            last = min(end, getdate(get_fiscal_year(current, company=params["company"])[2]))
            if last < current:
                raise ValueError("Invalid fiscal year end")
            part = original(**dict(params, filter_based_on="Date Range",
                                   period_start_date=current, period_end_date=last))
            for period in part:
                period.year_start_date, period.year_end_date = start, end
                if params["accumulated_values"] and not params["reset_period_on_fy_change"]:
                    period.label = range_label(start, period.to_date)
            output.extend(part)
            current = last + timedelta(days=1)
        return output

    periods._persian_split = True
    return periods


def apply(*args, **kwargs):
    iran.apply()
    if not getattr(iran.get_period_list, "_persian_split", False):
        if "split_on_fiscal_year" not in signature(iran.get_period_list).parameters:
            iran.get_period_list = _compatible_periods(iran.get_period_list)
            iran.apply()

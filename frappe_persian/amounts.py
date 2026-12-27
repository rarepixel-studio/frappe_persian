"""Field classification for the opt-in complete rial profile."""
# These fields can hold money even though their DocField type is Float.
# Mixed-use fields include fixed discounts, per-unit taxes and value thresholds.
AMOUNT_FLOATS = {
    "Account": {"tax_rate"},
    "Authorization Rule": {"value"},
    "Bin": {"stock_value", "valuation_rate"},
    "Bisect Nodes": {"balance_sheet_summary", "profit_loss_summary", "difference"},
    "BOM Operation": {"base_cost_per_unit", "cost_per_unit"},
    "Cashier Closing": {"custody", "expense", "net_amount", "outstanding_amount", "returns"},
    "Cashier Closing Payments": {"amount"},
    "Item": {"last_purchase_rate"},
    "Item Tax": {"minimum_net_rate", "maximum_net_rate"},
    "Item Tax Template Detail": {"tax_rate"},
    "Item Wise Tax Detail": {"rate"},
    "Loyalty Program": {"conversion_factor"},
    "Payment Entry Reference": {"payment_term_outstanding"},
    "Payment Schedule": {"discount"},
    "Payment Term": {"discount"},
    "Payment Terms Template Detail": {"discount"},
    "Payroll Correction Child": {"amount"},
    "Product Bundle Item": {"rate"},
    "Purchase Taxes and Charges": {"rate"},
    "Sales Taxes and Charges": {"rate"},
    "Serial and Batch Bundle": {"avg_rate", "total_amount"},
    "Serial and Batch Entry": {"incoming_rate", "outgoing_rate", "stock_value_difference"},
    "Serial No": {"purchase_rate"},
    "Shipping Rule Condition": {"from_value", "to_value"},
    "Supplier Scorecard Scoring Variable": {"value"},
    "Target Detail": {"target_amount"},
    "Tax Withholding Rate": {"cumulative_threshold", "single_threshold"},
    "Work Order Operation": {"hour_rate"},
    **{dt: {"margin_rate_or_amount"} for dt in (
        "Delivery Note Item", "POS Invoice Item", "Pricing Rule", "Purchase Invoice Item",
        "Purchase Order Item", "Purchase Receipt Item", "Quotation Item", "Sales Invoice Item",
        "Sales Order Item", "Supplier Quotation Item",
    )},
}

# Frappe v16 uses explicit presentation precision as SQL scale when setting
# length. Only these reviewed exceptions can opt into changing precision.
PRECISION_EXCEPTIONS = {
    "BOM Operation": {"hour_rate": 2},
    "Cashier Closing": {"returns": 2},
    "Dunning": {"dunning_fee": 2, "grand_total": 2, "total_interest": 2},
    "Job Applicant": {"lower_range": 0, "upper_range": 0},
    "Job Opening": {"lower_range": 0, "upper_range": 0},
    "Payment Reference": {"amount": 2},
    "Shipment": {"shipment_amount": 2, "value_of_goods": 2},
}

WORDS = {"in_words", "base_in_words", "total_amount_in_words", "total_in_words", "base_total_in_words"}


def role(dt, name, fieldtype):
    if (dt, name) == ("Currency", "smallest_currency_fraction_value"):
        return "fraction_unit"
    if name in WORDS:
        return "words"
    if fieldtype == "Currency":
        return "currency"
    if name in AMOUNT_FLOATS.get(dt, ()):
        return "amount_float"
    if fieldtype == "Float":
        return "other_float"
    return None

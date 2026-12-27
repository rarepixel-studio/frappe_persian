"""MariaDB currency capacity. Use Frappe metadata and never reduce stored scale."""
import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.database.schema import get_definition

# The existing general ledger policy is the default. Apply broader changes
# only after review and a rehearsal with the site's own installed apps.
LEDGER = ("GL Entry",)
CLOSING = LEDGER + ("Journal Entry", "Journal Entry Account", "Account Closing Balance")
OPERATIONS = CLOSING + (
    "Period Closing Voucher", "Payment Entry", "Payment Entry Reference",
    "Payment Entry Deduction", "Payment Ledger Entry", "Advance Payment Ledger Entry",
    "Payment Schedule", "Stock Entry", "Stock Entry Detail", "Stock Ledger Entry",
    "Stock Closing Balance", "Stock Reconciliation", "Stock Reconciliation Item",
    "Bin", "Serial and Batch Bundle", "Serial and Batch Entry",
    "Purchase Order", "Purchase Order Item", "Purchase Receipt", "Purchase Receipt Item",
    "Purchase Invoice", "Purchase Invoice Item", "Purchase Taxes and Charges",
    "Sales Order", "Sales Order Item", "Delivery Note", "Delivery Note Item",
    "Sales Invoice", "Sales Invoice Item", "Sales Taxes and Charges", "IR Cheque",
)
PROFILES = {"ledger": LEDGER, "closing": CLOSING, "operations": OPERATIONS}
# Only these Float fields hold stock amounts. Never widen quantities or percentages.
STOCK_VALUES = {
    "Bin": "stock_value",
    "Serial and Batch Bundle": "total_amount",
    "Serial and Batch Entry": "stock_value_difference",
}
WORDS = {"in_words", "base_in_words", "total_amount_in_words"}


def selected_doctypes():
    key = frappe.conf.get("frappe_persian_rial_profile", "ledger")
    if key not in PROFILES:
        raise ValueError("Unknown frappe_persian_rial_profile")
    return PROFILES[key]


def _columns(doctype):
    rows = frappe.db.sql("""
        SELECT column_name, data_type, numeric_precision, numeric_scale, character_maximum_length
          FROM information_schema.columns
         WHERE table_schema=database() AND table_name=%s
    """, ("tab" + doctype,))
    return {name: (kind, width, scale, chars) for name, kind, width, scale, chars in rows}


def _plan(doctype):
    columns = _columns(doctype)
    changes = {}
    meta = frappe.get_meta(doctype)
    if doctype in STOCK_VALUES and not meta.has_field(STOCK_VALUES[doctype]):
        raise RuntimeError(f"Review stock valuation fields in {doctype}")
    for field in meta.fields:
        if field.is_virtual:
            continue
        name = field.fieldname
        words = name in WORDS and field.fieldtype in ("Data", "Read Only")
        stock = name == STOCK_VALUES.get(doctype)
        if not (words or stock or field.fieldtype == "Currency"):
            continue
        if name not in columns:
            raise RuntimeError(f"Missing physical column {doctype}.{name}")
        kind, width, scale, chars = columns[name]
        length = int(field.length or 0)
        if words:
            if kind != "varchar":
                raise RuntimeError(f"Review text field {doctype}.{name}")
            if chars < 480:
                changes[name] = max(length, 480)
            continue
        if kind != "decimal" or field.fieldtype not in ("Currency", "Float"):
            raise RuntimeError(f"Review monetary field {doctype}.{name}")
        if width - scale >= 21:
            continue
        target = max(length, 30, 21 + scale)
        # Explicit length can silently turn display precision into storage
        # precision. Refuse that change instead of rounding existing data.
        definition = get_definition(field.fieldtype, precision=field.precision, length=target)
        if definition.lower() != f"decimal({target},{scale})":
            raise RuntimeError(f"Review scale of {doctype}.{name} before widening ({definition})")
        changes[name] = target
    return changes


def plan(profile="operations"):
    """Read-only preview, including amount-in-words fields."""
    return {dt: fields for dt in PROFILES[profile] if (fields := _plan(dt))}


def verify_fields(doctypes):
    for dt in doctypes:
        pending = _plan(dt)
        if pending:
            raise RuntimeError(f"Insufficient capacity in {dt}: {sorted(pending)}")


def ensure_currency_fields(doctypes):
    # Inspect every target before any DDL. MariaDB DDL can commit implicitly.
    todo = {dt: _plan(dt) for dt in doctypes}
    for dt, fields in todo.items():
        if not fields:
            continue
        for name, length in fields.items():
            if int(frappe.get_meta(dt).get_field(name).length or 0) < length:
                make_property_setter(dt, name, "length", str(length), "Int",
                                     validate_fields_for_doctype=False)
        frappe.clear_cache(doctype=dt)
        frappe.db.updatedb(dt)
    verify_fields(todo)
    return sum(map(len, todo.values()))

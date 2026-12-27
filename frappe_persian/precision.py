"""MariaDB currency capacity. Preserve declared precision and reject lossy conversions."""
import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.database.schema import get_definition

from frappe_persian.amounts import PRECISION_EXCEPTIONS, WORDS, role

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
# Legacy operations scope. The complete profile uses the reviewed list in amounts.py.
STOCK_VALUES = {
    "Bin": "stock_value",
    "Serial and Batch Bundle": "total_amount",
    "Serial and Batch Entry": "stock_value_difference",
}


def selected_profile():
    key = frappe.conf.get("frappe_persian_rial_profile", "ledger")
    if key not in PROFILES and key not in ("complete", "declared"):
        raise ValueError("Unknown frappe_persian_rial_profile")
    return key


def _targets(profile):
    if profile == "declared":
        hrms = "hrms" in frappe.get_installed_apps()
        return {dt: dict.fromkeys(fields, "numeric") for dt, fields in PRECISION_EXCEPTIONS.items()
                if hrms or dt not in ("Job Applicant", "Job Opening")}
    if profile == "complete":
        from frappe_persian.audit import targets
        return targets()
    return dict.fromkeys(PROFILES[profile])


def _columns(doctype):
    rows = frappe.db.sql("""
        SELECT column_name, data_type, numeric_precision, numeric_scale, character_maximum_length
          FROM information_schema.columns
         WHERE table_schema=database() AND table_name=%s
    """, ("tab" + doctype,))
    return {name: (kind, width, scale, chars) for name, kind, width, scale, chars in rows}


def _numeric_target(dt, field, scale, complete):
    name = field.fieldname
    length = max(int(field.length or 0), 30, 21 + scale)
    target_scale = PRECISION_EXCEPTIONS.get(dt, {}).get(name, scale) if complete else scale
    definition = get_definition(field.fieldtype, precision=field.precision, length=length)
    if definition.lower() != f"decimal({length},{target_scale})":
        raise RuntimeError(f"Review scale of {dt}.{name} before widening ({definition})")
    if target_scale < scale:
        # Only fixed, reviewed identifiers from PRECISION_EXCEPTIONS reach this SQL.
        # MariaDB rounds DECIMAL exactly. Never move these checks to Python floats.
        if frappe.db.sql(
            f"SELECT 1 FROM `tab{dt}` WHERE `{name}` <> ROUND(`{name}`, %s) LIMIT 1",
            (target_scale,),
        ):
            raise RuntimeError(f"Would round existing values in {dt}.{name}")
    return {"length": length}


def _plan(doctype, targets=None):
    columns = _columns(doctype)
    changes = {}
    meta = frappe.get_meta(doctype)
    complete = targets is not None
    if not complete:
        stock = STOCK_VALUES.get(doctype)
        targets = {
            field.fieldname: role(doctype, field.fieldname, field.fieldtype)
            for field in meta.fields if not field.is_virtual
            and (field.fieldtype == "Currency" or field.fieldname == stock or field.fieldname in WORDS)
        }
        if stock and stock not in targets:
            raise RuntimeError(f"Review stock valuation fields in {doctype}")

    for name, group in targets.items():
        field = meta.get_field(name)
        if not field or field.is_virtual or name not in columns:
            raise RuntimeError(f"Missing field or physical column {doctype}.{name}")
        kind, width, scale, chars = columns[name]
        if group == "words":
            if kind in ("text", "mediumtext", "longtext"):
                continue
            if kind != "varchar" or field.fieldtype not in ("Data", "Read Only"):
                raise RuntimeError(f"Review text field {doctype}.{name}")
            if chars < 480:
                changes[name] = {"length": max(int(field.length or 0), 480)}
            continue
        if kind != "decimal" or field.fieldtype not in ("Currency", "Float"):
            raise RuntimeError(f"Review monetary field {doctype}.{name}")
        declared = PRECISION_EXCEPTIONS.get(doctype, {}).get(name)
        if complete and declared is not None and str(field.precision) != str(declared):
            raise RuntimeError(f"Review changed precision for {doctype}.{name}")
        if complete and scale not in (9, declared):
            raise RuntimeError(f"Review nonstandard storage scale for {doctype}.{name}: {scale}")
        if width - scale < 21 or (complete and declared is not None and width < 30):
            changes[name] = _numeric_target(doctype, field, scale, complete)
        elif complete:
            # updatedb synchronizes the whole table. Don't trust a wide column
            # if the current metadata would narrow it on the next sync.
            expected = get_definition(field.fieldtype, precision=field.precision, length=field.length)
            if expected.lower() != f"decimal({width},{scale})":
                raise RuntimeError(f"Review storage/metadata mismatch for {doctype}.{name}")
    return changes


def _changes(targets):
    return {dt: changes for dt, names in targets.items() if (changes := _plan(dt, names))}


def plan(profile="operations"):
    """Read-only preview. Reject any change that would round stored amounts."""
    changes = _changes(_targets(profile))
    if profile == "complete":
        return changes
    return {dt: {name: props["length"] for name, props in fields.items()}
            for dt, fields in changes.items()}


def verify_fields(doctypes):
    _verify(dict.fromkeys(doctypes))


def _verify(targets):
    pending = _changes(targets)
    if pending:
        raise RuntimeError(f"Insufficient capacity: {pending}")


def preflight():
    profile = selected_profile()
    if profile in ("complete", "declared"):
        plan(profile)


def apply_declared():
    """Widen only the reviewed fields with an explicit precision, without changing profiles."""
    return _apply(_targets("declared"))


def _apply(targets):
    # Complete preflight before any setters or DDL. MariaDB can commit DDL separately.
    todo = _changes(targets)
    for dt, fields in todo.items():
        meta = frappe.get_meta(dt)
        for name, props in fields.items():
            length = props["length"]
            if int(meta.get_field(name).length or 0) < length:
                make_property_setter(dt, name, "length", str(length), "Int",
                                     validate_fields_for_doctype=False)
        frappe.clear_cache(doctype=dt)
        frappe.db.updatedb(dt)
    _verify(targets)
    return sum(map(len, todo.values()))


def sync():
    return _apply(_targets(selected_profile()))


def ensure_currency_fields(doctypes):
    """Compatibility API for dependent apps creating their own tables."""
    return _apply(dict.fromkeys(doctypes))

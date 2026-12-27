"""Read-only MariaDB inventory. Never read amounts or business records."""
from collections import Counter
from pathlib import Path

import frappe

from frappe_persian.amounts import AMOUNT_FLOATS, PRECISION_EXCEPTIONS, role
from frappe_persian.precision import OPERATIONS, STOCK_VALUES

TARGET_TYPES = {"currency", "amount_float", "words"}


def _reviewed_floats():
    reviewed = set()
    for row in Path(__file__).with_name("reviewed_floats.txt").read_text(encoding="utf8").splitlines():
        dt, names = row.split("|")
        reviewed.update((dt, name) for name in names.split())
    return reviewed


def _scan():
    # Join in memory. A correlated join to information_schema is very slow
    # on large sites, and an inner join hides missing physical columns.
    columns = {(table[3:], name): (kind, width, scale, size)
               for table, name, kind, width, scale, size in frappe.db.sql("""
        SELECT table_name, column_name, data_type, numeric_precision,
               numeric_scale, character_maximum_length
          FROM information_schema.columns
         WHERE table_schema=DATABASE() AND table_name LIKE 'tab%'
    """)}
    fields = frappe.db.sql("""
        SELECT d.name, x.fieldname, x.fieldtype, m.app_name, x.is_virtual, x.label
          FROM (
            SELECT parent, fieldname, fieldtype, is_virtual, label FROM tabDocField
            UNION ALL
            SELECT dt, fieldname, fieldtype, is_virtual, label FROM `tabCustom Field`
          ) x
          JOIN tabDocType d ON d.name=x.parent
          LEFT JOIN `tabModule Def` m ON m.name=d.module
         WHERE NOT d.issingle AND NOT IFNULL(d.is_virtual, 0)
         ORDER BY d.name, x.fieldname
    """)
    overrides = {(dt, name, prop): value for dt, name, prop, value in frappe.db.sql("""
        SELECT doc_type, field_name, property, value FROM `tabProperty Setter`
         WHERE property IN ('fieldtype', 'is_virtual') AND doctype_or_field='DocField'
    """)}
    reviewed = _reviewed_floats()
    result = {}
    issues = []
    seen = set()
    for dt, name, original, app, virtual, label in fields:
        if int(overrides.get((dt, name, "is_virtual"), virtual) or 0):
            continue
        fieldtype = overrides.get((dt, name, "fieldtype"), original)
        key = dt, name
        seen.add(key)
        group = role(dt, name, fieldtype)
        if not group:
            if (name or "").endswith("in_words") or "in words" in (label or "").lower():
                if fieldtype in ("Data", "Read Only", "Small Text", "Text", "Long Text"):
                    issues.append(f"Review words field {dt}.{name}")
            continue
        if key not in columns:
            issues.append(f"Missing column {dt}.{name}")
            continue
        kind, width, scale, size = columns[key]
        if group == "other_float":
            if key not in reviewed and name not in {"qty", "qty2", "qty_in", "qty_out"}:
                issues.append(f"Unclassified Float {dt}.{name}")
            continue
        if group == "words":
            sufficient = kind in ("varchar", "text", "mediumtext", "longtext") and size >= 480
        else:
            declared = PRECISION_EXCEPTIONS.get(dt, {}).get(name)
            valid = kind == "decimal" and scale in (9, declared)
            sufficient = valid and width - scale >= 21 and (declared is None or width >= 30)
            if group in TARGET_TYPES and not valid:
                issues.append(f"Unexpected storage for {dt}.{name}")
        record = result.setdefault(app or "unknown", {}).setdefault(dt, {})
        record[name] = {
            "type": group,
            "storage": f"{kind}({width},{scale})" if width else f"{kind}({size})",
            "under_1_trillion": width - scale <= 12 if kind == "decimal" else None,
            "operations_profile": dt in OPERATIONS and (
                group in ("currency", "words") or name == STOCK_VALUES.get(dt)),
            "pending": group in TARGET_TYPES and not sufficient,
        }

    for key, (kind, *_) in columns.items():
        if kind in ("decimal", "float", "double") and key not in seen:
            issues.append(f"Unmapped numeric column {key[0]}.{key[1]}")
    available = {dt for dt, _ in seen}
    for dt, names in AMOUNT_FLOATS.items():
        if dt in available:
            for name in names:
                if (dt, name) not in seen:
                    issues.append(f"Missing reviewed amount {dt}.{name}")
    return result, issues


def inventory():
    """Physical currency, reviewed monetary floats and amount-in-words fields by app."""
    return _scan()[0]


def targets():
    tables, issues = _scan()
    if issues:
        raise RuntimeError(f"Review rial inventory before migration: {issues}")
    return {dt: selected for app in tables.values() for dt, fields in app.items()
            if (selected := {name: info["type"] for name, info in fields.items()
                             if info["type"] in TARGET_TYPES})}


def coverage():
    """Compare physical capacity with the complete profile, independent of the DDL planner."""
    tables, issues = _scan()
    counts = Counter()
    pending = Counter()
    affected = set()
    for app in tables.values():
        for dt, fields in app.items():
            for info in fields.values():
                counts[info["type"]] += 1
                if info["pending"]:
                    pending[info["type"]] += 1
                    affected.add(dt)
    return {"fields": dict(counts), "pending": dict(pending),
            "pending_doctypes": len(affected), "review": issues}


def summary():
    """Group physical Currency columns by application."""
    result = {}
    for app, tables in inventory().items():
        counts = Counter()
        narrow = set()
        for dt, columns in tables.items():
            for field in columns.values():
                if field["type"] in ("currency", "fraction_unit"):
                    counts[field["storage"]] += 1
                    if field["under_1_trillion"]:
                        narrow.add(dt)
        result[app] = {"currency": dict(counts), "narrow_doctypes": len(narrow)}
    return result

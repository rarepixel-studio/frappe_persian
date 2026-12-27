"""Read-only MariaDB inventory. No business records, company names or amounts."""
from collections import Counter

import frappe

from frappe_persian.precision import OPERATIONS, STOCK_VALUES, WORDS


def inventory():
    """Inspect installed field definitions AND their storage, including custom fields."""
    rows = frappe.db.sql("""
        SELECT x.parent, x.fieldname, x.fieldtype, m.app_name, c.data_type,
               c.numeric_precision, c.numeric_scale, c.character_maximum_length
          FROM (
            SELECT parent, fieldname, fieldtype FROM tabDocField WHERE NOT IFNULL(is_virtual, 0)
            UNION ALL
            SELECT dt, fieldname, fieldtype FROM `tabCustom Field` WHERE NOT IFNULL(is_virtual, 0)
          ) x
          JOIN tabDocType d ON d.name=x.parent
          JOIN `tabModule Def` m ON m.name=d.module
          JOIN information_schema.columns c
            ON c.table_schema=DATABASE() AND c.table_name=CONCAT('tab',x.parent)
           AND c.column_name=x.fieldname
         WHERE x.fieldtype='Currency'
            OR (x.fieldtype='Float' AND x.fieldname REGEXP 'amount|value|cost|balance')
            OR x.fieldname LIKE '%in_words'
         ORDER BY m.app_name, x.parent, x.fieldname
    """)
    result = {}
    for dt, name, fieldtype, app, kind, width, scale, length in rows:
        if fieldtype == "Currency":
            group = "currency"
        elif name in WORDS:
            group = "words"
        elif name == STOCK_VALUES.get(dt):
            group = "stock_amount"
        else:
            group = "review_float"
        record = result.setdefault(app, {}).setdefault(dt, {})
        record[name] = {
            "type": group,
            "storage": f"{kind}({width},{scale})" if width else f"{kind}({length})",
            "under_1_trillion": width - scale <= 12 if kind == "decimal" else None,
            "operations_profile": dt in OPERATIONS and group != "review_float",
        }
    return result


def summary():
    """Group physical Currency columns by application, separately from other candidates."""
    result = {}
    for app, tables in inventory().items():
        counts = Counter()
        narrow = set()
        for dt, columns in tables.items():
            for field in columns.values():
                if field["type"] == "currency":
                    counts[field["storage"]] += 1
                    if field["under_1_trillion"]:
                        narrow.add(dt)
        result[app] = {"currency": dict(counts), "narrow_doctypes": len(narrow)}
    return result

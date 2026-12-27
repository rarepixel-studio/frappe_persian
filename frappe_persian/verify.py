import frappe as f
import json


def translations():
    """Check the loaded catalog, including late overrides from other apps."""
    import csv
    import re
    from pathlib import Path
    from frappe.translate import get_all_translations

    messages = get_all_translations('fa')
    seen = set()
    accounts = set()
    path = Path(f.get_app_path('frappe_persian', 'translations', 'fa.csv'))
    with path.open(encoding='utf-8', newline='') as stream:
        for row in csv.reader(stream):
            source, target, *context = row
            key = ':'.join([source, *context])
            assert key not in seen and messages.get(key) == target, key
            assert re.search('[آ-ی]', target) and not re.search('[۰-۹٠-٩]', target), key
            assert sorted(re.findall(r'\{\d+\}', source)) == sorted(re.findall(r'\{\d+\}', target)), key
            seen.add(key)
            if context == ['Persian Account']:
                accounts.add(source)
    missing = []
    for path in Path(f.get_app_path('erpnext')).glob('*/doctype/*/*.json'):
        doc = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(doc, dict) or doc.get('doctype') != 'DocType' or doc.get('issingle') or doc.get('istable'):
            continue
        desc = doc.get('description') or ''
        if re.search('[a-zA-Z]{2}', desc) and not re.search('[آ-ی]', messages.get(desc, desc)):
            missing.append(doc['name'])
    assert not missing, missing
    return len(seen), accounts


def rial_storage():
    """Run on a rehearsal copy. Only write to temporary tables on a separate connection."""
    from collections import Counter
    from contextlib import closing
    from uuid import uuid4

    from frappe_persian import audit, precision

    stats = audit.coverage()
    if stats["review"] or stats["pending"] or precision.plan("complete"):
        raise RuntimeError(f"Unresolved rial capacity: {stats}")

    counts = Counter()
    with closing(f.db.get_connection()) as conn, closing(conn.cursor()) as cursor:
        for dt, fields in audit.targets().items():
            table = "rial_check_" + uuid4().hex
            names = ["`" + name.replace("`", "``") + "`" for name in fields]
            source = dt.replace("`", "``")
            cursor.execute(f"CREATE TEMPORARY TABLE {table} AS "
                           f"SELECT {', '.join(names)} FROM `tab{source}` WHERE 0")
            # Compare as text. Python's float conversion would invalidate this test.
            placeholders = ", ".join(["%s"] * len(names))
            as_text = ", ".join(f"CAST({name} AS CHAR)" for name in names)
            columns = precision._columns(dt)
            expected = []
            for sign in ("", "-"):
                values = []
                for name, group in fields.items():
                    if group == "words":
                        values.append("ر" * 480)
                        continue
                    _, width, scale, _ = columns[name]
                    fraction = "." + "123456789"[:scale] if scale else ""
                    values.append(sign + "9" * (width - scale) + fraction)
                values = tuple(values)
                cursor.execute(f"INSERT INTO {table} VALUES ({placeholders})", values)
                expected.append(values)
            cursor.execute(f"SELECT {as_text} FROM {table}")
            if sorted(cursor.fetchall()) != sorted(expected):
                raise RuntimeError(f"Rial storage round trip failed for {dt}")
            counts.update(fields.values())
            cursor.execute(f"DROP TEMPORARY TABLE {table}")
    return dict(counts)

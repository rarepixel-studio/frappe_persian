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

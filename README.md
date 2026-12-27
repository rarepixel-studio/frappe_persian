# Frappe Persian 0.1.0

Local Frappe app for Persian Desk, Jalali reporting and large rial amounts. It requires ERPNext and unmodified ERPNext Iran. The tested versions are Frappe 16.68.0, ERPNext 16.64.0 and ERPNext Iran 0.1.6 on MariaDB. This app contains no business imports, company IDs or private site data.

## Installation

Use the Frappe app name `frappe_persian` in Bench. Place the checkout under `apps/frappe_persian` on the bench, make the package importable, register it in `sites/apps.txt` and serve `frappe_persian/public` as `/assets/frappe_persian`. A normal Bench app install handles the asset link via its build step. The Docker deployment uses a read-only bind mount and a link in the shared assets volume. Install dependencies first. Rehearse on an isolated restore before changing an existing site.

```sh
bench --site SITE install-app frappe_persian
bench --site SITE execute frappe_persian.audit.summary
bench --site SITE execute frappe_persian.precision.plan
```

[Hooks](frappe_persian/hooks.py) register the [Desk assets](frappe_persian/public/), calendar compatibility and schema policy. The [dictionary](frappe_persian/translations/fa.csv) uses the separate `Persian Account` context for standard account labels. Labels only affect the account tree and standard report rendering. Original IDs, links and numbered accounts are preserved. Preserve placeholder numbers and English digits when editing translations. Clear the translation and site caches after edits. Bump asset URL versions when changing CSS or JS.

## Rial storage

[Precision policy](frappe_persian/precision.py) applies Frappe length properties during install and migration. The default `ledger` profile covers GL Entry. No change is made to display precision, exchange rates, quantities, stored balances or rounding settings. The helper `ensure_currency_fields(doctypes)` also lets a dependent app request the same treatment for its own DocTypes after creating them.

| Profile | Coverage |
| --- | --- |
| ledger | GL Entry |
| closing | Ledger plus Journal Entry, Journal Entry Account and Account Closing Balance |
| operations | Closing plus the selected payments, purchases, sales, inventory and cheque tables listed in the policy |

The preview `precision.plan` defaults to operations. To inspect a specific profile pass `--kwargs '{"profile":"closing"}'`. It returns pending length changes by DocType. The read-only [inventory](frappe_persian/audit.py) covers Currency fields, amount-in-words columns and potential Float amount fields. Review its candidates individually. A narrow unit price or rate may never need a larger range. Some ERPNext workflows and third-party apps fall outside the operations list.

Use the following only on a backed-up rehearsal site when testing a broader profile. MariaDB table changes may commit separately and require locks. Review the plan and repeat it after migration. The second plan should be empty for the chosen profile. Switching back to a smaller profile never requests narrower columns.

```sh
bench --site SITE set-config frappe_persian_rial_profile operations
bench --site SITE migrate
bench --site SITE execute frappe_persian.precision.plan
bench --site SITE execute frappe_persian.audit.summary
```

The target for standard money columns is DECIMAL(30,9), with 21 integer digits. Only three identified stock amounts stored as Float are included. Selected short amount-in-words fields receive at least 480 characters. The policy stops if setting a length would change the current storage scale. Database capacity does not guarantee exact fractional calculations in Python or JavaScript. Verify report results, printed text, posting, cancellation and closing on a copy before operational use.

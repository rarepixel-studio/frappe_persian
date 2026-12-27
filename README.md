# Frappe Persian 0.2.0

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

[Precision policy](frappe_persian/precision.py) applies Frappe length properties during install and migration. The default `ledger` profile covers GL Entry. The three original profiles leave display precision alone. The new complete profile has separately gated precision exceptions. No profile changes the global rounding settings, exchange rates or quantities. The helper `ensure_currency_fields(doctypes)` also lets a dependent app request the same treatment for its own DocTypes after creating them.

| Profile | Coverage |
| --- | --- |
| ledger | GL Entry |
| closing | Ledger plus Journal Entry, Journal Entry Account and Account Closing Balance |
| operations | Closing plus selected payments, purchases, sales, inventory and cheque tables |
| complete | All physical monetary Currency fields, reviewed amount-bearing Float fields and amount-in-words fields in installed apps, including custom fields |

The read-only [inventory](frappe_persian/audit.py) compares standard and custom definitions, field type overrides and MariaDB columns. `precision.plan` defaults to operations and accepts a profile name. Complete returns individual property changes per field. The narrower plans return lengths. `audit.coverage` always measures the complete scope, even on sites using the default ledger policy.

```sh
bench --site SITE execute frappe_persian.audit.coverage
bench --site SITE execute frappe_persian.precision.plan --kwargs '{"profile":"complete"}'
```

### Complete profile safeguards

The [amount list](frappe_persian/amounts.py) identifies Float fields that can contain prices, thresholds, discounts, taxes per unit, costs and totals. The [reviewed exclusions](frappe_persian/reviewed_floats.txt) record the other Float fields by DocType. Ordinary quantity names are also excluded. Missing physical columns, unknown Float fields, unmapped decimal columns or unreviewed changes to numeric scale stop complete migration for review. Check new apps, custom labels, changed field meanings and nonstandard storage on each upgrade. Virtual and Single DocTypes do not have dedicated table columns. The currency fraction unit is a rounding increment.

The target is DECIMAL(30,9), with 21 whole digits and 9 fractional digits. Amounts in words need at least 480 characters. Existing large text fields stay unchanged. A broad schema change may lock tables and MariaDB can commit individual changes separately. Back up first, inspect the plan and use a private test restore.

**Review any proposed precision override separately.** In the tested Frappe version, supplying a length makes the explicit field precision determine the SQL scale. The complete plan can preserve 9 stored decimal places for the [listed exceptions](frappe_persian/amounts.py) by raising field precision from 0 or 2 to 9. This can change formatting and application rounding for these fields. By default the app stops before applying any of those changes. The other profiles never enable the override. Review the exceptions on the intended site, including HRMS salary ranges if installed.

For a backed-up **rehearsal only**, after reviewing the plan and the precision impacts, run the following. Omit the first command if no precision changes are needed.

```sh
bench --site SITE set-config frappe_persian_allow_precision_9 1
bench --site SITE set-config frappe_persian_rial_profile complete
bench --site SITE migrate
bench --site SITE execute frappe_persian.audit.coverage
bench --site SITE execute frappe_persian.verify.rial_storage
```

Expect empty `pending` and `review` and an empty second plan. The [storage test](frappe_persian/verify.py) copies column definitions into temporary tables on a separate connection and compares positive and negative 21-digit values with 9 fractional digits as strings. It also tests 480 characters of Persian text. Run the guard tests from the Bench directory with `env/bin/python -m unittest frappe_persian.test_precision` when the app is importable.

Switching profiles or disabling the opt-in does not undo existing setters. Restore a matching backup and code to roll back. Storage tests do not measure Python or JavaScript floating-point accuracy. Separately verify posting, cancellation, stock valuation, closing and printed totals for each workflow used on the site.

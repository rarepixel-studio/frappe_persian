# Frappe Persian

Persian translations, right-to-left layout fixes, Jalali financial reports and support for large Iranian rial (IRR) amounts in ERPNext v16. Frappe Persian installs alongside [ERPNext Iran](https://github.com/bijanshdevops/erpnext_iran) and leaves its source files unchanged.

<div dir="rtl" lang="fa">

این افزونه در کنار ERPNext Iran نصب می‌شود و ترجمه‌های فارسی، چیدمان راست‌به‌چپ و گزارش‌های مالی شمسی را بهبود می‌دهد. در نمایش مبالغ ریالی، صفرهای اضافی بعد از ممیز حذف می‌شوند و رقم‌های معنادار باقی می‌مانند.

**پیش از نصب نسخه پشتیبان بگیرید.** نصب افزونه به‌صورت پیش‌فرض ظرفیت ستون‌های مبلغ در دفتر کل را در صورت نیاز افزایش می‌دهد. ابتدا نصب و ارتقا را روی یک نسخه آزمایشی از سایت بررسی کنید.

</div>

> [!IMPORTANT]
> **Installation can change your database.** The default `ledger` profile widens monetary fields in GL Entry when needed. Back up the database, files and configuration, then rehearse installation and upgrades on an isolated restore. See [Rial storage](#rial-storage) before installing.

## What changes in Desk

| Area | What you’ll see |
| --- | --- |
| Persian interface | 482 translation entries, including 95 standard account labels. The account tree and financial statements keep the original account IDs and links. |
| RTL layout | Fixes for unwanted horizontal scrolling around charts and clipped Persian sidebar labels. |
| Jalali dates | The date picker respects the English digit setting. Financial reports support ERPNext v16’s fiscal year split option when using Jalali periods. Dates remain Gregorian in storage. |
| Ledger preview | A Persian debit and credit summary on desktop and mobile, with a detailed grid for sorting and filtering. |
| Banking | Persian labels for the standalone Banking page, its five tabs, balances and transaction matching. Date filters remain Gregorian. |
| Rial display | Whole amounts such as `1,234,000` and fractional rates such as `1,234.00025` in Desk and standard print formatting. |

## Installation

Use an existing Bench with ERPNext v16 and Python 3.12 or later. The tested combination is Frappe 16.68.0, ERPNext 16.64.0, ERPNext Iran 0.1.6 and MariaDB. The [calendar adapter](frappe_persian/periods.py) relies on the report APIs in these versions. Check compatibility before upgrading either dependency.

Run these commands from the Bench directory on a **test site**. Replace `example.localhost` with your site name. Skip the first two app commands if ERPNext Iran is already installed.

```sh
SITE=example.localhost
bench get-app https://github.com/bijanshdevops/erpnext_iran
bench --site "$SITE" install-app erpnext_iran
bench get-app https://github.com/rarepixel-studio/frappe_persian
bench build --app frappe_persian
bench --site "$SITE" install-app frappe_persian
bench --site "$SITE" clear-cache
bench --site "$SITE" list-apps
```

Select Persian (`fa`) as the user language and reload Desk. Configure Jalali reporting and digit preferences in ERPNext Iran. Use an IRR company to check the currency examples.

### Accounting ledger preview

Open **پیش‌نمایش سند حسابداری** on a draft transaction. The summary puts the account, debit and credit first. Shared posting dates and cost centers appear above the entries. Select **جدول تفصیلی** to filter and sort all columns. **نمای خلاصه** returns to the unfiltered summary.

The [preview](frappe_persian/public/ledger_preview.js) uses the existing ERPNext response and preserves masked fields. Stock previews remain unchanged. After upgrades, compare the order of the 10 fields returned by `get_accounting_ledger_preview` with the dialog’s column order.

### Rial display

The [Desk formatter](frappe_persian/public/rial.js) covers currency cells and editable Currency controls. The [Python formatter](frappe_persian/rial.py) handles explicit IRR values and standard report money calls that use the default IRR currency.

| Input in IRR | Display with comma grouping |
| --- | --- |
| `1234000.00` | `1,234,000` |
| `-1234.0002500` | `-1,234.00025` |
| `0.000` | `0` |

Formatting leaves parsing, posting precision and numeric exports unchanged. It cannot recover digits lost during calculation or transport.

## Rial storage

The [installation and migration hooks](frappe_persian/hooks.py) apply the selected [storage profile](frappe_persian/precision.py) through Frappe field length properties. No profile changes global rounding settings. The site configuration key is `frappe_persian_rial_profile`.

| Profile | Fields covered |
| --- | --- |
| `ledger` (default) | GL Entry |
| `closing` | Ledger plus Journal Entry, Journal Entry Account and Account Closing Balance |
| `operations` | Closing plus selected payment, purchase, sales, stock and cheque tables |
| `declared` | Only the 8 ERPNext fields and 4 optional HRMS fields with reviewed explicit precision |
| `complete` | Physical Currency amount fields, reviewed monetary Float fields and amounts in words across installed apps, including custom fields |

### Preview changes

These commands are read-only. Run them after installation to check the default profile and inspect broader options.

```sh
bench --site "$SITE" execute frappe_persian.audit.summary
bench --site "$SITE" execute frappe_persian.precision.plan --kwargs '{"profile":"ledger"}'
bench --site "$SITE" execute frappe_persian.precision.plan --kwargs '{"profile":"operations"}'
bench --site "$SITE" execute frappe_persian.audit.coverage
```

An empty plan means the selected fields meet the target. Specify the profile explicitly because `precision.plan` defaults to `operations`. The [coverage audit](frappe_persian/audit.py) always evaluates the complete scope, so a narrower installation can still show pending fields.

### Fields with declared precision

Most monetary columns target `DECIMAL(30,9)`, with 21 whole digits and 9 fractional digits. Frappe v16 uses explicit field precision as the SQL scale when a length is supplied. The [reviewed exceptions](frappe_persian/amounts.py) target `DECIMAL(30,2)` for 8 ERPNext fields and `DECIMAL(30,0)` for 4 HRMS salary ranges. The planner stops if the declared precision differs or reducing scale would round an existing value. Review any previous precision overrides before proceeding.

For a one-time change to those fields on a backed-up test site with writes paused, run the plan, review it, then apply and recheck. This leaves the configured profile unchanged.

```sh
bench --site "$SITE" execute frappe_persian.precision.plan --kwargs '{"profile":"declared"}'
bench --site "$SITE" execute frappe_persian.precision.apply_declared
bench --site "$SITE" execute frappe_persian.precision.plan --kwargs '{"profile":"declared"}'
```

### Complete profile safeguards

The complete profile checks the [monetary field list](frappe_persian/amounts.py) and [reviewed Float exclusions](frappe_persian/reviewed_floats.txt). Unknown Float fields, missing columns, unmapped numeric columns or unexpected scales can block migration. Review custom fields and new apps before proceeding. Amounts in words need at least 480 characters. Existing large text fields stay unchanged.

**Rehearse on a disposable restore with writes paused.** MariaDB may lock tables and commit schema changes separately. Review the plan before changing the profile.

```sh
bench --site "$SITE" execute frappe_persian.precision.plan --kwargs '{"profile":"complete"}'
```

After reviewing and accepting the plan on the restore, run the migration and repeat the checks.

```sh
bench --site "$SITE" set-config frappe_persian_rial_profile complete
bench --site "$SITE" migrate
bench --site "$SITE" execute frappe_persian.precision.plan --kwargs '{"profile":"complete"}'
bench --site "$SITE" execute frappe_persian.audit.coverage
bench --site "$SITE" execute frappe_persian.verify.rial_storage
```

Expect an empty second plan and empty `pending` and `review` results. The storage check uses temporary tables to test signed values and Persian text. Separately verify calculation accuracy, posting, cancellation, stock valuation, closing and printed totals.

**Rollback** requires restoring matching code, database, files and configuration. Switching to a narrower profile leaves existing field length settings in place.

## Testing and translations

Run the unit tests from the Bench directory. The translation check needs an installed site.

```sh
env/bin/python -m unittest frappe_persian.test_rial frappe_persian.test_precision frappe_persian.test_banking
bench --site "$SITE" execute frappe_persian.verify.translations
```

The [Banking hook](frappe_persian/banking.py) uses the session translation dictionary and adds page-specific Persian labels before React starts. It targets the loader in ERPNext 16.64.0 on `/banking` and its subpages. If the loader changes, the hook leaves the page untouched. After upgrades, check the title, five tabs and search box in Persian and English.

When editing [Persian translations](frappe_persian/translations/fa.csv), preserve numbered placeholders, English digits and the `Persian Account` context. The optional [category dictionary](frappe_persian/account_categories.csv) and [extended account labels](frappe_persian/public/account_labels.js) are included for custom integrations and are disabled by default.

After changing assets, update the version in [hooks.py](frappe_persian/hooks.py), rebuild assets, clear the site cache and reload Desk. Check account links, Jalali month boundaries, ledger previews and print output with fictional transactions. Use synthetic data in issue reports and remove site URLs, credentials and business records from logs and screenshots.

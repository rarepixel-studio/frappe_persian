"""Persian text for ERPNext 16.64's standalone Banking React page."""
import json

# Override ambiguous accounting terms only in Banking. Desk uses the same keys
# for unrelated actions. The rest of the labels come from the session catalog.
LABELS = {
    "Banking": "بانکداری",
    "Match and Reconcile": "تطبیق و مغایرت‌گیری",
    "Reconciliation Statement": "صورت مغایرت بانکی",
    "Clearance Summary": "خلاصه تسویه‌ها",
    "Incorrectly Cleared": "تسویه‌های نادرست",
    "Opening Balance": "مانده ابتدای دوره",
    "Closing (system)": "مانده پایان دوره (سیستم)",
    "Closing (statement)": "مانده پایان دوره (بانک)",
    "Closing Balance": "مانده پایان دوره",
    "Difference": "مغایرت",
    "Reconciled": "تطبیق‌شده",
    "Partially Reconciled": "تطبیق جزئی",
    "Unreconciled": "تطبیق‌نشده",
    "Unreconciled Transactions": "تراکنش‌های تطبیق‌نشده",
    "Match or Create": "تطبیق یا ایجاد سند",
    "Match": "تطبیق",
    "Matched": "تطبیق‌شده",
    "Reconcile": "تطبیق",
    "Select a transaction to match and reconcile with vouchers": "برای تطبیق با اسناد، یک تراکنش انتخاب کنید",
    "No unreconciled transactions found": "تراکنش تطبیق‌نشده‌ای وجود ندارد",
    "Import your bank statement to get started.": "برای شروع، فایل صورتحساب بانکی را وارد کنید.",
    "Import Bank Statement": "ورود صورتحساب بانکی",
    "There are {0} unreconciled transactions before {1}.": "پیش از {1}، تعداد {0} تراکنش تطبیق‌نشده وجود دارد.",
    "result": "نتیجه",
    "results": "نتیجه",
    "As of {0}": "تا تاریخ {0}",
    "Balances as per bank statement before {0}": "مانده طبق صورتحساب بانک پیش از {0}",
    "Closing Balance as of {}": "مانده پایان دوره تا تاریخ {}",
    "Closing balance on bank statement as of {0}": "مانده صورتحساب بانک تا تاریخ {0}",
    "Enter the closing balance you see in your bank statement for {0} as of the {1}":
        "مانده پایانی صورتحساب بانکی {0} را تا تاریخ {1} وارد کنید.",
    "Company": "شرکت",
    "Drag to reorder": "برای تغییر ترتیب بکشید",
    "Payment Details": "جزئیات پرداخت",
    "Preferences": "تنظیمات کاربر",
    "Select date": "انتخاب تاریخ",
    "Switch between light, dark, or system theme": "انتخاب ظاهر روشن، تیره یا مطابق سیستم",
    "Updating...": "در حال به‌روزرسانی…",
    "This Fiscal Year": "سال مالی جاری",
    "Last Fiscal Year": "سال مالی قبل",
    "Q1": "سه‌ماهه اول",
    "Q2": "سه‌ماهه دوم",
    "Q3": "سه‌ماهه سوم",
    "Q4": "سه‌ماهه چهارم",
}


# Keep the replacement specific to the standalone loader in ERPNext 16.64.
# Do not swallow unrelated inline scripts if its implementation changes.
_LOADER = """frappe._translations_loaded = fetch(
      `/api/method/frappe.translate.get_boot_translations?v=${frappe.boot.translations_version}&lang=${frappe.boot.lang}`,
      {
        credentials: "same-origin",
        headers: {
          "X-Frappe-CSRF-Token": frappe.csrf_token,
          "Accept": "application/json"
        }
      }
    ).then(r => r.json()).then(data => {
      frappe._messages = data.message || {};
    }).catch(() => { });"""


def localize(request, response):
    """Reuse the authorized boot payload before the deferred React module runs."""
    if request.path != "/banking" and not request.path.startswith("/banking/"):
        return
    if response.status_code != 200 or response.mimetype != "text/html":
        return
    if response.is_streamed or response.direct_passthrough or response.headers.get("Content-Encoding"):
        return
    html = response.get_data(as_text=True)
    if '<html lang="fa"' not in html or "frappe.boot = JSON.parse(" not in html:
        return

    # The standalone template fetches a method absent in Frappe 16.68. Match
    # only that loader. A changed template must be reviewed on upgrade.
    start = html.rfind("frappe._translations_loaded = fetch(")
    end = html.find("</script>", start)
    if start < 0 or end < 0 or html[start:end].strip() != _LOADER:
        return

    labels = json.dumps(LABELS).replace("<", r"\u003c")
    loader = (
        f"frappe._messages = Object.assign({{}}, frappe.boot.__messages, {labels});\n"
        "    frappe._translations_loaded = Promise.resolve();\n  "
    )
    head = html[:start].replace("<title>Banking |", "<title>بانکداری |", 1)
    response.set_data(head + loader + html[end:])

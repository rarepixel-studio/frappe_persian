app_name = "frappe_persian"
app_title = "Frappe Persian"
app_publisher = "Frappe Persian"
app_description = "Persian Desk, Jalali reporting and rial amounts for ERPNext"
app_email = "admin@localhost.local"
required_apps = ["erpnext", "erpnext_iran"]

app_include_css = [
    "/assets/frappe_persian/desk.css?v=1",
    "/assets/frappe_persian/ledger_preview.css?v=2",
]
app_include_js = [
    "/assets/frappe_persian/picker.js?v=1",
    "/assets/frappe_persian/accounts.js?v=1",
    "/assets/frappe_persian/rial.js?v=2",
    "/assets/frappe_persian/ledger_preview.js?v=2",
]
doctype_tree_js = {"Account": "public/account_tree.js"}

before_request = ["frappe_persian.periods.apply", "frappe_persian.rial.apply"]
after_request = ["frappe_persian.banking.localize"]
before_job = ["frappe_persian.periods.apply", "frappe_persian.rial.apply"]
before_install = "frappe_persian.install.preflight"
before_migrate = "frappe_persian.install.preflight"
after_install = "frappe_persian.install.sync"
after_migrate = "frappe_persian.install.sync"

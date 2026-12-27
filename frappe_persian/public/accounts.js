// Translate only standard, unnumbered accounts in the current company.
// Keep the original account ID for tree navigation, exports and ledger links.
(() => {
    frappe.provide("frappe_persian");
    frappe_persian.accountLabel = (name, id, number) => {
        if (frappe.boot?.lang !== "fa" || !name || number || !id?.startsWith(name + " - ")) return name;
        return frappe._messages[name + ":Persian Account"] || name;
    };

    // ERPNext's standard formatter builds the drill-down using the original
    // row, then passes the visible label to Frappe's cell formatter.
    const statements = window.erpnext?.financial_statements;
    const render = statements?._format_standard_report;
    if (!render) return;
    statements._format_standard_report = function (value, row, column, data, format, filter) {
        if (column.fieldname === "account" && data?.account_name && !data.section_name) {
            const label = frappe_persian.accountLabel(data.account_name, data.account, data.account_number);
            if (label !== data.account_name) {
                const original = format;
                format = (text, ...args) => original(text === data.account_name ? label : text, ...args);
            }
        }
        return render.call(this, value, row, column, data, format, filter);
    };
})();

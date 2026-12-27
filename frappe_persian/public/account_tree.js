// Frappe appends this hook after ERPNext's Account tree settings.
(() => {
    const settings = frappe.treeview_settings.Account;
    const original = settings.get_label;
    settings.get_label = function (node) {
        const data = node.data;
        if (data?.account_name && !node.is_root) {
            const label = frappe_persian.accountLabel(data.account_name, data.value, data.account_number);
            if (label !== data.account_name) return frappe.utils.escape_html(label);
        }
        return original.call(this, node);
    };
})();

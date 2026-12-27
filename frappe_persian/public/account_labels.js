// Display labels only. Frappe's subject links and Link controls retain the original IDs.
(() => {
    function label(doctype, value) {
        if (frappe.boot?.lang !== "fa" || !value || typeof value !== "string") return value;
        if (doctype === "Account Category") {
            return frappe._messages[value + ":Persian Account Category"] || value;
        }
        if (doctype === "Account") {
            const separator = value.lastIndexOf(" - ");
            if (separator > 0) {
                const name = value.slice(0, separator);
                return frappe_persian.accountLabel(name, value) + value.slice(separator);
            }
        }
        return value;
    }

    frappe.provide("frappe.listview_settings");
    for (const [doctype, field] of [["Account Category", "account_category_name"], ["Account", "account_name"]]) {
        const settings = frappe.listview_settings[doctype] ??= {};
        const formatters = settings.formatters ??= {};
        // Frappe assigns the subject via textContent, but other columns accept HTML.
        formatters.name = (value, df, doc) => doc.account_number ? value : label(doctype, doc.name);
        formatters[field] = (value, df, doc) => {
            const text = doctype === "Account"
                ? frappe_persian.accountLabel(value, doc.name, doc.account_number)
                : label(doctype, value);
            return frappe.utils.escape_html(text || "");
        };
    }

    // Link controls map the rendered label back to the selected ID in title_value_map.
    const link = frappe.ui.form.ControlLink.prototype;
    const translate = link.get_translated;
    link.get_translated = function (value) {
        const text = label(this.get_options(), value);
        return text !== value ? text : translate.call(this, value);
    };

    const getTitle = frappe.utils.get_link_title;
    frappe.utils.get_link_title = function (doctype, name) {
        const text = label(doctype, name);
        return text !== name ? text : getTitle.call(this, doctype, name);
    };

    $(document).on("form-refresh", (_event, form) => {
        const frm = form?.doc ? form : window.cur_frm;
        if (!frm?.doc || frm.is_new() || frm.doc.account_number) return;
        const title = label(frm.doctype, frm.doc.name);
        if (title !== frm.doc.name) frm.page.set_title(title);
    });
})();

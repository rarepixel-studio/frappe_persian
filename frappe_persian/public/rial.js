// Display the value supplied to Desk, independently of posting/input precision.
(() => {
    const original = window.format_currency;
    if (!original || original.rialDisplay) return;

    // Pass decimal strings straight to Intl, avoiding a lossy Number conversion.
    const grouped = new Intl.NumberFormat("en-US", { maximumFractionDigits: 20 });
    const indian = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 20 });
    function rialNumber(value, format) {
        if (value == null || String(value).trim() === "" || !Number.isFinite(Number(value))) {
            return null;
        }
        const info = get_number_format_info(format);
        const decimal = info.decimal_str || (info.group_sep === "." ? "," : ".");
        const formatter = format === "#,##,###.##" ? indian : grouped;
        return formatter.format(Number(value) === 0 ? 0 : value)
            .replace(/[,.]/g, mark => mark === "," ? info.group_sep : decimal);
    }

    function isRial(currency) {
        return (currency || frappe.boot?.sysdefaults?.currency) === "IRR";
    }

    window.format_currency = function (value, currency, decimals) {
        if (isRial(currency)) {
            // List view substitutes an empty string for a zero amount.
            if (value === "" || value == null) return original(value, "IRR", 0);
            const text = rialNumber(value, get_number_format("IRR"));
            // Let Frappe place, translate or hide the symbol as configured.
            if (text !== null) return original(0, "IRR", 0).replace("0", text);
        }
        return original(value, currency, decimals);
    };
    window.format_currency.rialDisplay = true;
    const legacy = window.fmt_money;
    window.fmt_money = (value, currency) => isRial(currency)
        ? window.format_currency(value, currency) : legacy(value, currency);

    // Editable currency controls bypass format_currency. Leave parse and
    // get_precision intact, including for rates in child tables.
    const control = frappe.ui.form.ControlCurrency.prototype;
    const input = control.format_for_input;
    control.format_for_input = function (value) {
        if (isRial(frappe.meta.get_field_currency(this.df, this.get_doc()))) {
            const text = rialNumber(value, this.get_number_format());
            if (text !== null) return text;
        }
        return input.call(this, value);
    };
})();

// ERPNext v16 sends positional GL rows and localized labels without field names.
// Keep the original preview request, permissions and masked values intact.
(() => {
    const preview = window.erpnext?.accounts?.ledger_preview;
    if (!preview) return;
    const original = preview.make_dialog;
    const title = "پیش‌نمایش سند حسابداری";
    const labels = ["تاریخ ثبت", "حساب", "بدهکار", "بستانکار", "حساب مقابل",
        "نوع طرف حساب", "طرف حساب", "مرکز هزینه", "نوع سند مقابل", "سند مقابل"];

    function display(value, column, index) {
        if (column.fieldtype === "Currency") {
            return format_currency(value || 0, column.options);
        }
        if (!value || column.fieldtype === "Data") return value ?? "";
        if (index === 0) {
            const mode = frappe.boot.erpnext_iran?.jalali_display;
            const date = window.erpnext_iran?.format_jalali(value);
            if (date && mode === "Jalali and Gregorian") return date + " (" + value + ")";
            return date && mode === "Jalali" ? date : value;
        }
        return index === 5 || index === 8 ? __(value) : value;
    }

    function summary(columns, rows) {
        const view = $('<div class="fp-summary">');
        const info = $('<div class="fp-info">').appendTo(view);
        const table = $("<table>").attr("aria-label", title).appendTo(view);
        const head = $("<tr>").appendTo($("<thead>").appendTo(table));
        const body = $("<tbody>").appendTo(table);
        const fields = [[1], [2], [3], [4], [6, 5], [9, 8]];
        for (const i of [0, 7]) {
            const value = rows[0][i];
            if (rows.some(row => row[i] !== value)) {
                fields.push([i]);
            } else if (value) {
                const item = $("<span>").text(labels[i] + " ").appendTo(info);
                $("<bdi>").text(display(value, columns[i], i)).appendTo(item);
            }
        }
        const visible = fields.filter(([i, type]) => i <= 3 ||
            rows.some(row => row[i] || row[type]));
        for (const [i] of visible) {
            const unit = columns[i].options === "IRR" ? " (ریال)" : "";
            $('<th scope="col">').text(labels[i] + unit).appendTo(head);
        }
        for (const row of rows) {
            const tr = $("<tr>").appendTo(body);
            for (const [i, type] of visible) {
                const cell = $("<td>").attr("data-label", labels[i]).appendTo(tr);
                const col = columns[i];
                let value = display(row[i], col, i);
                if (col.fieldtype === "Currency") {
                    cell.addClass("fp-amount").toggleClass("fp-zero", !Number(row[i]));
                    if (col.options === "IRR") {
                        value = value.replace("﷼", "").trim();
                        cell.attr("data-label", labels[i] + " (ریال)");
                    }
                    if (value.length > 15) cell.addClass("fp-long");
                }
                if (!value && !row[type] && i > 3) cell.addClass("fp-empty");
                $("<bdi>").text(value || "—").appendTo(cell);
                if (row[type]) {
                    $("<small>").text(display(row[type], columns[type], type)).appendTo(cell);
                }
            }
        }
        return view;
    }

    function details(container, columns, rows) {
        const widths = [130, 300, 190, 190, 220, 155, 160, 160, 170, 210];
        return new frappe.DataTable(container, {
            direction: "rtl", inlineFilters: true, dynamicRowHeight: true,
            checkboxColumn: false, data: rows.map(row => row.slice()),
            columns: columns.map((col, i) => ({
                ...col, width: widths[i], align: "right",
                name: col.options ? labels[i] + " (" + col.options + ")" : labels[i],
                format: value => "<bdi>" + frappe.utils.escape_html(
                    String(display(value, col, i))) + "</bdi>",
            })),
        });
    }

    preview.make_dialog = function (label, fieldname, columns, rows) {
        if (frappe.boot.lang !== "fa" || fieldname !== "accounting_ledger_preview_html") {
            return original.apply(this, arguments);
        }
        if (!rows.length) return frappe.msgprint("این سند اثری بر دفتر کل ندارد.");
        if (columns.length !== labels.length || rows.some(row => row.length !== labels.length)) {
            return original.call(this, title, fieldname, columns, rows);
        }

        const dialog = new frappe.ui.Dialog({
            size: "extra-large", title, fields: [{ fieldtype: "HTML", fieldname }],
        });
        dialog.$wrapper.addClass("fp-ledger").attr("dir", "rtl");
        const root = $(dialog.get_field(fieldname).wrapper);
        const view = summary(columns, rows).appendTo(root);
        const grid = $('<div class="fp-details" hidden>').appendTo(root);
        let datatable;
        const toggle = $('<button type="button" class="btn btn-default btn-sm fp-toggle">')
            .text("جدول تفصیلی").prependTo(root).on("click", () => {
                const detailed = grid.prop("hidden");
                view.prop("hidden", detailed);
                grid.prop("hidden", !detailed);
                toggle.text(detailed ? "نمای خلاصه" : "جدول تفصیلی");
                if (detailed) datatable ??= details(grid[0], columns, rows);
            });
        dialog.$wrapper.one("hidden.bs.modal", () => {
            datatable?.destroy();
            dialog.$wrapper.remove();
        });
        dialog.show();
    };
})();

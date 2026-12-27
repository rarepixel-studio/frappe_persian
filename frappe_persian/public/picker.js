// Iran 0.1.6 renders Persian digits unconditionally inside the singleton
// date popup. Change only its labels, never input values or stored dates.
(() => {
    function watchPicker() {
        const popup = document.querySelector("body > .ir-jpicker");
        if (!popup) return false;

        function updateLabels() {
            const settings = window.frappe?.boot?.erpnext_iran;
            if (!settings || settings.persian_digits) return;
            for (const el of popup.querySelectorAll("[data-iso], .ir-jp-year option, .ir-jp-second")) {
                const text = el.textContent;
                const english = text.replace(/[۰-۹]/g, d => String(d.charCodeAt(0) - 0x06f0));
                if (text !== english) el.textContent = english;
            }
        }
        new MutationObserver(updateLabels).observe(popup, {childList: true});
        updateLabels();
        return true;
    }

    function start() {
        if (watchPicker()) return;
        const observer = new MutationObserver(() => {
            if (watchPicker()) observer.disconnect();
        });
        observer.observe(document.body, {childList: true});
    }
    if (document.body) start();
    else document.addEventListener("DOMContentLoaded", start, {once: true});
})();

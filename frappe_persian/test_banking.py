"""Banking localization must leave the original boot payload and other pages alone."""
import re
import unittest
from types import SimpleNamespace

from werkzeug.wrappers import Response

from frappe_persian.banking import LABELS, localize
from frappe_persian.hooks import after_request


PAGE = """<html lang="fa" dir="rtl"><title>Banking | ERPNext</title>
<script>
frappe.boot = JSON.parse('{"__messages":{"Search":"جستجو"}}');
frappe._translations_loaded = fetch(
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
    }).catch(() => { });
</script></html>"""


def render(path="/banking", body=PAGE, status=200, mime="text/html"):
    response = Response(body, status=status, mimetype=mime)
    localize(SimpleNamespace(path=path), response)
    return response.get_data(as_text=True)


class BankingTest(unittest.TestCase):
    def test_loader(self):
        self.assertEqual(after_request.count("frappe_persian.banking.localize"), 1)
        for route in ("/banking", "/banking/statement-importer"):
            html = render(route)
            self.assertIn("بانکداری | ERPNext", html)
            self.assertIn("frappe.boot.__messages", html)
            self.assertIn('{"__messages":{"Search":"جستجو"}}', html)
            self.assertNotIn("get_boot_translations", html)
            self.assertEqual(render(route, html), html)

    def test_scope(self):
        for route in ("/desk", "/banking-other", "/api/method/banking"):
            self.assertEqual(render(route), PAGE)
        for body in (PAGE.replace('"fa"', '"en"'), PAGE.replace("get_boot_translations", "new_api"),
                     PAGE.replace("frappe.boot = JSON.parse", "other"), PAGE.replace("</script>", ""),
                     PAGE.replace("data.message", "data.new_structure"),
                     PAGE.replace("</script>", "other.catch(() => { });</script>")):
            self.assertEqual(render(body=body), body)
        self.assertEqual(render(status=403), PAGE)
        self.assertEqual(render(mime="application/json"), PAGE)

    def test_non_text_payloads(self):
        request = SimpleNamespace(path="/banking")
        response = Response(iter([PAGE]), mimetype="text/html")
        localize(request, response)
        self.assertTrue(response.is_streamed)
        response = Response(b"\xff", mimetype="text/html", headers={"Content-Encoding": "gzip"})
        localize(request, response)
        self.assertEqual(response.get_data(), b"\xff")

    def test_placeholders(self):
        for key, text in LABELS.items():
            self.assertEqual(sorted(re.findall(r"\{\d*\}", key)), sorted(re.findall(r"\{\d*\}", text)))
            self.assertNotRegex(text, "[۰-۹٠-٩]")

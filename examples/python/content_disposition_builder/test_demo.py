"""Expected outcomes from the article. Author: Sandeep Belgavi."""
import email
import email.policy
import http.server
import io
import unittest
import urllib.parse
from cd_header import content_disposition, safe_name


class FakeHandler(http.server.BaseHTTPRequestHandler):
    def __init__(self):
        self.request_version = "HTTP/1.1"
        self._headers_buffer = []
        self.wfile = io.BytesIO()


def raw_headers(value):
    h = FakeHandler()
    h.send_header("Content-Disposition", value)
    h.end_headers()
    return h.wfile.getvalue().decode()


class BuilderTests(unittest.TestCase):
    def test_worked_example(self):
        self.assertEqual(content_disposition("Géetha return.pdf"),
                         "attachment; filename=\"G_etha return.pdf\"; filename*=UTF-8''G%C3%A9etha%20return.pdf")
        self.assertEqual(safe_name("invoice.pdf.exe"), "invoice_pdf.exe")
        self.assertEqual(safe_name("CON.txt"), "_CON.txt")
        self.assertEqual(safe_name("lpt1"), "_lpt1")
        self.assertEqual(safe_name(".bashrc"), "bashrc")
        self.assertEqual(safe_name("report.pdf. "), "report.pdf")

    def test_control_and_format_characters_rejected(self):
        for bad in ["a\rb.pdf", "a\nb.pdf", "a\x00b.pdf", "a\tb.pdf", "a\u200bb.pdf", "a\u202eb.pdf"]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                content_disposition(bad)

    def test_no_path_or_quote_survives(self):
        for name in ["../../etc/report.pdf", "..\\..\\Windows\\report.pdf", 'Jenya"s list.pdf', "a:b*c?.pdf"]:
            v = safe_name(name)
            self.assertFalse(set(v) & set('/\\:*?"<>|'), v)

    def test_length_cap_keeps_extension(self):
        v = safe_name("x" * 300 + ".pdf")
        self.assertEqual(len(v), 120)
        self.assertTrue(v.endswith(".pdf"))

    def test_empty_stem_gets_default(self):
        self.assertEqual(safe_name("..."), "download")
        self.assertEqual(safe_name(".pdf"), "pdf")

    def test_star_round_trips_and_fallback_is_ascii(self):
        for name in ["Géetha return.pdf", "ಜೆನ್ಯ.pdf", "Hansini notes.txt"]:
            header = content_disposition(name)
            star = header.split("filename*=UTF-8''")[1]
            self.assertEqual(urllib.parse.unquote(star), safe_name(name))
            header.split('filename="')[1].split('"')[0].encode("ascii")

    def test_builder_output_writes_one_header_line(self):
        raw = raw_headers(content_disposition("Dinky report.pdf"))
        self.assertEqual(raw.count("\r\n"), 2)

    def test_http_server_does_not_validate_raw_values(self):
        raw = raw_headers('attachment; filename="a.pdf"\r\nSet-Cookie: session=forged')
        self.assertIn("\r\nSet-Cookie: session=forged\r\n", raw)

    def test_email_parser_prefers_plain_filename(self):
        msg = email.message_from_string(
            "Content-Disposition: attachment; filename=\"return.pdf\"; filename*=UTF-8''G%C3%A9etha%20return.pdf\n\nx",
            policy=email.policy.default)
        self.assertEqual(msg.get_filename(), "return.pdf")

    def test_disposition_type_is_checked(self):
        with self.assertRaises(ValueError):
            content_disposition("a.pdf", disposition="attachment; x=1")


if __name__ == "__main__":
    unittest.main()

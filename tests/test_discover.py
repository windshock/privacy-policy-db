import http.server
import threading
import unittest

from ppdb import discover

HOME = """<html><head><meta charset="euc-kr"></head><body>
<a href="/about">회사소개</a>
<footer><a href="/policy/privacy.do"><strong>개인정보처리방침</strong></a>
<a href="https://other.test/privacy">Privacy Policy</a><a href="javascript:void(0)">개인정보처리방침</a></footer>
</body></html>"""
POLICY = "<html><body><h1>개인정보 처리방침</h1></body></html>"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        host = self.headers.get("Host", "")
        if self.path == "/" and host.startswith("127.0.0.1"):
            body, ctype = HOME.encode("euc-kr"), "text/html"
        elif self.path == "/privacy" and host.startswith("localhost"):
            body, ctype = POLICY.encode(), "text/html; charset=utf-8"
        elif self.path == "/":
            body, ctype = b"<html><body>no links</body></html>", "text/html"
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class DiscoverTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_footer_links_parsing(self):
        links = discover.footer_links(HOME, "https://a.test/")
        self.assertEqual([u for u, _ in links], ["https://a.test/policy/privacy.do", "https://other.test/privacy"])

    def test_footer_then_known_path(self):
        fetcher = discover.Fetcher(min_interval=0, timeout=3)
        info = {"name": "가상", "domains": [f"127.0.0.1:{self.port}"], "header_urls": ["https://old.test/p"]}
        rows = discover.discover_org("org:가상", info, fetcher)
        vias = [(r["discovered_via"], r["status"], r["domain_match"]) for r in rows]
        self.assertEqual(vias, [("legacy_header", "candidate", 0), ("footer_link", "active", 1),
                                ("footer_link", "candidate", 0)])
        self.assertEqual(rows[1]["url"], f"http://127.0.0.1:{self.port}/policy/privacy.do")
        info = {"name": "나", "domains": [f"localhost:{self.port}"], "header_urls": []}
        rows = discover.discover_org("org:나", info, fetcher)
        self.assertEqual([(r["discovered_via"], r["url"]) for r in rows],
                         [("known_path", f"http://localhost:{self.port}/privacy")])

    def test_unreachable(self):
        rows = discover.discover_org("org:x", {"name": "x", "domains": ["127.0.0.1:1"], "header_urls": []},
                                     discover.Fetcher(min_interval=0, timeout=1))
        self.assertEqual((rows[0]["status"], rows[0]["discovered_via"]), ("gone", "footer_link"))


if __name__ == "__main__":
    unittest.main()

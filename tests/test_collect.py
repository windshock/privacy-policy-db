import gzip
import http.server
import json
import threading
import unittest

from helpers import Fixture

from ppdb import check, collect

POLICY = """<!doctype html><html><head><meta charset="utf-8"><title>개인정보처리방침</title></head><body>
<nav>메뉴 로그인</nav>
<h1>개인정보 처리방침</h1>
<h2>1. 개인정보의 처리 목적</h2><p>보유 및 이용 기간, 파기, 정보주체 권리, 보호책임자 안내</p>
<h2>4. 개인정보 처리의 위탁</h2>
<table><tr><th>수탁업체</th><th>위탁업무</th></tr>
<tr><td rowspan="2">가상물류</td><td>배송</td></tr><tr><td>반품</td></tr>
<tr><td>가상콜센터</td><td>상담</td></tr></table>
<table id="big"><tr><th>구분</th><th>수탁업체</th></tr>
<tr><td rowspan="60">긴서비스</td><td>가상0</td></tr><!--ROWS--></table>
<div style="display:none" id="acc">숨김수탁사 <b>가상숨김</b></div>
<div id="xhr"></div>
<iframe src="/frame"></iframe>
<script>fetch('/api.json').then(r => r.json()).then(j => { document.getElementById('xhr').textContent = j.name; });</script>
</body></html>"""
POLICY = POLICY.replace("<!--ROWS-->", "".join(f"<tr><td>가상{i}</td></tr>" for i in range(1, 60)))
def tiny_pdf(text):
    """글꼴 하나와 ASCII 문장 하나만 있는 최소 PDF."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>stream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)


FRAME = "<html><body><p>제3자 제공: 가상프레임</p></body></html>"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/old.pdf":
            body = tiny_pdf("Trustee Alpha    Delivery")
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.end_headers()
            self.wfile.write(body)
            return
        routes = {"/policy": (POLICY, "text/html; charset=utf-8"), "/frame": (FRAME, "text/html; charset=utf-8"),
                  "/api.json": (json.dumps({"name": "XHR가상"}), "application/json")}
        if self.path not in routes:
            self.send_response(404)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body>not found</body></html>")
            return
        body, ctype = routes[self.path]
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def log_message(self, *args):
        pass


def playwright_ok():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
        return True
    except Exception:
        return False


@unittest.skipUnless(playwright_ok(), "Playwright Chromium 없음")
class CollectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.fx = Fixture()
        cls.out = cls.fx.root / "data/captures"
        with collect.Collector(out_dir=cls.out, min_interval=0) as c:
            cls.ok = c.capture("org:가상상사", cls.base + "/policy", None, "manual")
            cls.bad = c.capture("org:가상상사", cls.base + "/missing", None, "manual")
            cls.pdf = c.capture("org:가상상사", cls.base + "/old.pdf", None, "manual")
            cls.wb = c.capture("org:가상상사", "https://orig.test/privacy", None, "discovered",
                               archive={"url": cls.base + "/policy", "timestamp": "20200105063000"})

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.fx.close()

    def test_text_includes_hidden_frames_and_xhr(self):
        text = (self.out / self.ok["capture_id"] / "text.txt").read_text(encoding="utf-8")
        self.assertEqual(self.ok["status"], "ok")
        self.assertIn("가상물류\t배송", text)
        self.assertIn("숨김수탁사 가상숨김", text)
        self.assertIn("XHR가상", text)
        self.assertIn("[frame 1:", text)
        self.assertIn("가상프레임", text)
        self.assertEqual(self.ok["doc_quality"], "policy")

    def test_tables_expand_rowspan(self):
        tables = json.loads((self.out / self.ok["capture_id"] / "tables.json").read_text(encoding="utf-8"))
        self.assertEqual(tables[0]["rows"], [["수탁업체", "위탁업무"], ["가상물류", "배송"], ["가상물류", "반품"],
                                             ["가상콜센터", "상담"]])
        self.assertEqual(tables[0]["header_row"], 0)

    def test_long_rowspan_and_retable(self):
        bundle = self.out / self.ok["capture_id"]
        tables = json.loads((bundle / "tables.json").read_text(encoding="utf-8"))
        self.assertEqual(tables[1]["rows"][-1], ["긴서비스", "가상59"])
        before_text = (bundle / "text.txt").read_bytes()
        (bundle / "tables.json").write_text("[]\n", encoding="utf-8")  # 손상된 표를 흉내 낸다
        self.assertEqual(collect.retable(self.out, "test", {self.ok["capture_id"]}), 1)
        self.assertEqual(json.loads((bundle / "tables.json").read_text(encoding="utf-8")), tables)
        self.assertEqual((bundle / "text.txt").read_bytes(), before_text)
        meta = json.loads((bundle / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["tables_regenerated"][0]["reason"], "test")

    @unittest.skipUnless(__import__("shutil").which("pdftotext"), "pdftotext 없음")
    def test_pdf_capture(self):
        self.assertEqual((self.pdf["status"], self.pdf["kind"]), ("ok", "pdf"))
        text = (self.out / self.pdf["capture_id"] / "text.txt").read_text(encoding="utf-8")
        self.assertIn("Trustee Alpha\tDelivery", text)  # 공백 2칸 이상 → 탭
        self.assertFalse(self.pdf["files"]["raw/document.pdf"]["committed"])

    def test_wayback_capture_keeps_original_url(self):
        self.assertEqual((self.wb["method"], self.wb["status"]), ("wayback", "ok"))
        self.assertEqual((self.wb["requested_url"], self.wb["collected_at"]), ("https://orig.test/privacy", "2020-01-05T06:30:00+00:00"))
        self.assertTrue(self.wb["archive_url"].endswith("/policy"))

    def test_warc_and_hashes(self):
        bundle = self.out / self.ok["capture_id"]
        warc = gzip.decompress((bundle / "raw/capture.warc.gz").read_bytes())
        self.assertEqual(warc.count(b"WARC-Type: response"), self.ok["warc_responses"])
        self.assertIn(b"XHR", warc)
        self.assertIn(b"/frame", warc)
        import hashlib
        for name, info in self.ok["files"].items():
            self.assertEqual(hashlib.sha256((bundle / name).read_bytes()).hexdigest(), info["sha256"], name)
        self.assertTrue(self.ok["files"]["text.txt"]["committed"])
        self.assertFalse(self.ok["files"]["raw/capture.warc.gz"]["committed"])

    def test_failure_and_load(self):
        self.assertEqual((self.bad["status"], self.bad["failure_reason"]), ("failed", "HTTP 404"))
        conn = self.fx.connect("collect.sqlite")
        self.assertEqual(collect.load_bundles(conn, self.out, self.fx.root), 4)
        rows = {r["capture_id"]: r for r in conn.execute("SELECT * FROM capture")}
        ok, bad = rows[self.ok["capture_id"]], rows[self.bad["capture_id"]]
        self.assertEqual((ok["status"], ok["collected_at_kind"], ok["url_basis"]), ("ok", "exact", "manual"))
        self.assertEqual((bad["status"], bad["sha256"]), ("failed", None))
        self.assertEqual(check.run_checks(conn, self.fx.root), [])
        self.assertEqual(collect.load_bundles(conn, self.out, self.fx.root), 4)  # 재적재해도 행이 늘지 않는다
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM capture").fetchone()[0], 4)
        wb = conn.execute("SELECT method, source_url, collected_at_basis FROM capture WHERE capture_id = ?",
                          (self.wb["capture_id"],)).fetchone()
        self.assertEqual(tuple(wb), ("wayback", "https://orig.test/privacy", "Wayback Machine 보관 시각(UTC)"))
        conn.close()


if __name__ == "__main__":
    unittest.main()

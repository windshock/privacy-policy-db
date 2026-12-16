import hashlib
import json
import unittest

from helpers import Fixture

from ppdb import check, collect, extract, query

TABLES = [
    {"frame": 0, "header_row": 0, "rows": [["수탁업체", "위탁업무"], ["가상물류", "배송"]]},
    {"frame": 0, "header_row": 0, "rows": [["제공받는 자", "제공 목적", "제공 항목"], ["가상카드, 가상은행", "포인트 적립", "이름"]]},
    {"frame": 0, "header_row": 0, "rows": [["위탁받는 자(수탁자)", "위탁업무", "재위탁", "재위탁 업무"],
                                            ["가상플래닛", "앱 운영", "가상센터", "콜센터 운영"]]},
    {"frame": 0, "header_row": 0, "rows": [["구분(서비스명)", "위탁 협력 회사", "위탁 업무 내용", "위탁 업무 내용"],
                                            ["구분(서비스명)", "위탁 협력 회사", "재위탁 협력 회사", "재위탁 업무 내용"]]},
    {"frame": 0, "header_row": -1, "rows": [["서비스A", "가상플래닛", "보험 보상 운영", "보험 보상 운영"],
                                             ["서비스A", "가상플래닛", "가상재수탁", "보상센터 운영"]]},
    {"frame": 0, "header_row": 0, "rows": [["기관명", "연락처"], ["가상기관", "02-000-0000"]]},
]
TEXT = """개인정보 처리방침
처리 목적, 보유 기간, 파기, 정보주체, 보호책임자
개인정보 처리의 위탁
수탁업체\t위탁업무
가상물류\t배송
위탁받는 자(수탁자)\t위탁업무\t재위탁\t재위탁 업무
가상플래닛\t앱 운영\t가상센터\t콜센터 운영
서비스A\t가상플래닛\t보험 보상 운영\t보험 보상 운영
가상플래닛\t가상재수탁\t보상센터 운영
개인정보의 제3자 제공
제공받는 자\t제공 목적\t제공 항목
가상카드, 가상은행\t포인트 적립\t이름
기관명\t연락처
가상기관\t02-000-0000
"""


def write_bundle(root, capture_id="cap_test0000000001", org="org:가상상사", text=TEXT, tables=TABLES):
    bundle = root / "data/captures" / capture_id
    bundle.mkdir(parents=True)
    text = text.encode("utf-8")
    tables = json.dumps(tables, ensure_ascii=False).encode("utf-8")
    (bundle / "text.txt").write_bytes(text)
    (bundle / "tables.json").write_bytes(tables)
    files = {n: {"sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "committed": True}
             for n, b in (("text.txt", text), ("tables.json", tables))}
    meta = {"capture_id": capture_id, "org_id": org, "requested_url": "https://a.test/privacy", "url_basis": "manual",
            "collected_at": "2026-12-14T00:00:00+00:00", "collector_version": "test", "status": "ok",
            "text_sha256": files["text.txt"]["sha256"], "doc_quality": "policy", "quality_basis": "test", "files": files}
    (bundle / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


class ExtractTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        write_bundle(self.fx.root)
        self.conn = self.fx.connect()
        collect.load_bundles(self.conn, self.fx.root / "data/captures", self.fx.root)
        self.counts = extract.run(self.conn, self.fx.root)

    def tearDown(self):
        self.conn.close()
        self.fx.close()

    def claims(self):
        return {(r["kind"], r["to_name_raw"], r["task"] or r["purpose"], json.loads(r["origin_detail"]).get("parent"),
                 json.loads(r["origin_detail"]).get("service"))
                for r in self.conn.execute("SELECT * FROM claim WHERE origin = 'extractor'")}

    def test_claims_by_table_shape(self):
        self.assertEqual(self.claims(), {
            ("outsourcing", "가상물류", "배송", None, None),
            ("third_party_provision", "가상카드", "포인트 적립", None, None),
            ("third_party_provision", "가상은행", "포인트 적립", None, None),
            ("outsourcing", "가상플래닛", "앱 운영", None, None),
            ("sub_outsourcing", "가상센터", "콜센터 운영", "가상플래닛", None),
            ("outsourcing", "가상플래닛", "보험 보상 운영", None, "서비스A"),
            ("sub_outsourcing", "가상재수탁", "보상센터 운영", "가상플래닛", "서비스A"),
        })
        self.assertEqual(self.counts["tables_no_header"], 1)  # 기관명·연락처 표는 관계 표가 아니다
        self.assertEqual(self.counts["tables_inherited_header"], 1)
        self.assertEqual(check.run_checks(self.conn, self.fx.root), [])

    def test_evidence_prefers_row_with_task(self):
        row = self.conn.execute("SELECT e.quote, e.locator_status FROM evidence e JOIN claim c USING (claim_id) "
                                "WHERE c.to_name_raw = '가상재수탁'").fetchone()
        self.assertEqual(tuple(row), ("가상플래닛\t가상재수탁\t보상센터 운영", "exact"))
        row = self.conn.execute("SELECT e.quote FROM evidence e JOIN claim c USING (claim_id) "
                                "WHERE c.to_name_raw = '가상플래닛' AND c.task = '보험 보상 운영'").fetchone()
        self.assertEqual(row[0], "서비스A\t가상플래닛\t보험 보상 운영\t보험 보상 운영")

    def test_deterministic_and_via_query(self):
        before = sorted(r[0] for r in self.conn.execute("SELECT claim_id FROM claim WHERE origin = 'extractor'"))
        extract.run(self.conn, self.fx.root)
        self.assertEqual(sorted(r[0] for r in self.conn.execute("SELECT claim_id FROM claim WHERE origin = 'extractor'")),
                         before)
        result = query.relations(self.conn, "가상플래닛", "via")
        self.assertEqual(sorted(r["to_name"] for r in result["rows"]), ["가상센터", "가상재수탁"])
        incoming = query.relations(self.conn, "가상플래닛", "incoming")
        self.assertEqual(len(incoming["rows"]), 2)


class TextTablesTest(unittest.TestCase):
    def test_tab_blocks_become_tables(self):
        text = "제4조(개인정보의 처리 위탁)\n안내 문장\n수탁업체\t위탁업무 내용\t보유기간\n\n(주)가상A\t결제\t탈퇴 시\n\n(주)가상B\t포인트\t탈퇴 시\n제5조\n"
        tables = extract.text_tables(text)
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]["rows"][1:], [["(주)가상A", "결제", "탈퇴 시"], ["(주)가상B", "포인트", "탈퇴 시"]])

    def test_pdf_layout_continuation_and_wrapped_rows(self):
        text = ("구분 (서비스명)\t위탁 협력회사\t위탁 업무 내용\n가상돌봄\t가상망㈜\t서버운용\n가상플래닛\t서버운용\n"
                "가상보안\t유지보수 및 웹\n사이트 운영\n제6조 제3자 제공\n")
        rows = extract.text_tables(text)[0]["rows"][1:]
        self.assertEqual(rows, [["가상돌봄", "가상망㈜", "서버운용"], ["가상돌봄", "가상플래닛", "서버운용"],
                                ["가상돌봄", "가상보안", "유지보수 및 웹 사이트 운영"]])


class VersionLinkTest(unittest.TestCase):
    def test_links_options_and_label_dates(self):
        from ppdb import versions
        dom = ('<a href="/etc/privacy_230529.do">2023년 05월 29일 개인정보처리방침</a><a href="/about">회사소개</a>'
               '<a href="/files/old.pdf">이전 방침(PDF)</a><a href="https://other.test/p">이전 방침</a>'
               '<select><option value="91">2025-09-24 ~ 2025-10-27 적용</option><option value="x y">기타</option></select>')
        found = versions.find_versions("https://a.test/etc/privacy.do", dom, ["https://a.test/etc/privacy.do?seqNo=5"])
        self.assertEqual([(u, h) for u, _, h in found], [
            ("https://a.test/etc/privacy_230529.do", "link"), ("https://a.test/files/old.pdf", "pdf"),
            ("https://a.test/etc/privacy.do?seqNo=91", "option_param")])
        m = versions.LABEL_DATE.search("이전 개인정보처리방침 (2026년 9월 8일~2026년 11월 2일)")
        self.assertEqual(m.groups(), ("2026", "9", "8"))


class InlineClaimsTest(unittest.TestCase):
    def test_label_value_lines(self):
        text = ("5. 개인정보처리 위탁\n- 위탁받는 자 (수탁자) : (주)가상아이시티\n- 위탁하는 업무의 내용 : 홈페이지 운영\n"
                "1) 위탁 대상자 : (주)가상시스\n2) 위탁업무 내용 : 웹사이트 관리\n수탁업체: 가상텍, 장점석 주임\n")
        got = [(k, c, t) for k, c, t, _ in extract.inline_claims(text)]
        self.assertEqual(got, [("outsourcing", "(주)가상아이시티", "홈페이지 운영"), ("outsourcing", "(주)가상시스", "웹사이트 관리"),
                               ("outsourcing", "가상텍, 장점석 주임", None)])


class DedupeTest(unittest.TestCase):
    def test_identical_recapture_points_to_original(self):
        fx = Fixture()
        try:
            write_bundle(fx.root, "cap_a")
            write_bundle(fx.root, "cap_b")
            mb = fx.root / "data/captures/cap_b/meta.json"
            meta = json.loads(mb.read_text(encoding="utf-8"))
            meta["collected_at"] = "2026-12-21T00:00:00+00:00"
            mb.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(collect.dedupe_bundles(fx.root / "data/captures"), 1)
            self.assertFalse((fx.root / "data/captures/cap_b/text.txt").exists())
            self.assertEqual(json.loads(mb.read_text(encoding="utf-8"))["dedup_of"], "cap_a")
            conn = fx.connect()
            collect.load_bundles(conn, fx.root / "data/captures", fx.root)
            extract.run(conn, fx.root)
            n = dict(conn.execute("SELECT capture_id, COUNT(*) FROM claim GROUP BY capture_id").fetchall())
            self.assertEqual(n["cap_a"], n["cap_b"])  # 같은 내용에서 같은 주장
            self.assertEqual(check.run_checks(conn, fx.root), [])
            conn.close()
        finally:
            fx.close()

    def test_dedup_chain_resolves_to_original(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            caps = Path(tmp)
            for cid, dedup in (("cap_a", None), ("cap_b", "cap_a"), ("cap_c", "cap_b")):
                (caps / cid).mkdir()
                meta = {"capture_id": cid, "status": "ok", "collected_at": cid, "requested_url": "u", "files": {}}
                if dedup:
                    meta["dedup_of"] = dedup
                (caps / cid / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
            (caps / "cap_a/tables.json").write_text("[]", encoding="utf-8")
            (caps / "cap_b/tables.json").write_text("[]", encoding="utf-8")  # 되살아난 파일
            self.assertEqual(collect.bundle_file(caps, {"capture_id": "cap_c", "dedup_of": "cap_b"}, "tables.json"),
                             caps / "cap_b/tables.json")
            collect.dedupe_bundles(caps)
            self.assertFalse((caps / "cap_b/tables.json").exists())
            self.assertEqual(json.loads((caps / "cap_c/meta.json").read_text())["dedup_of"], "cap_a")
            self.assertEqual(collect.bundle_file(caps, {"capture_id": "cap_c", "dedup_of": "cap_b"}, "tables.json"),
                             caps / "cap_a/tables.json")


class NameFilterTest(unittest.TestCase):
    def test_rejects_durations_cookies_and_trailing_etc(self):
        self.assertEqual(extract.split_names("LGU+ 등), 1년, ㈜가상, 사용자 행동을 추적"), ["LGU+", "㈜가상"])
        self.assertEqual(extract.classify_table(["쿠키명", "제공받는 자", "목적"]), [])

    def test_attachment_links(self):
        from ppdb import versions
        dom = ('<a href="/download/20240129/Attachment_4.Consignment.pdf">[개인정보 처리 위탁]</a>'
               '<a href="/help/page08.do">개인정보 처리 위탁현황 자세히보기</a>'
               '<a href="/privacy?v=3">이전 개인정보 처리방침 (2023.01.01)</a>'
               '<a href="/notice">공지사항</a><a href="mailto:a@b.test">위탁 문의</a>')
        got = versions.find_attachments("https://example.test/privacy", dom)
        self.assertEqual([u for u, _ in got], ["https://example.test/download/20240129/Attachment_4.Consignment.pdf",
                                               "https://example.test/help/page08.do"])

    def test_bulk_list_and_merged_cells_stay_small(self):
        import sqlite3
        from collections import Counter
        from ppdb import db
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        db.migrate(conn)
        conn.execute("PRAGMA foreign_keys=OFF")
        dealers = ", ".join(f"가상대리점{i:04d}" for i in range(500))
        rows = [["수탁업체", "위탁업무"], ["가상물류", "배송"], ["가상콜", "가상콜"], [dealers, dealers]]
        counts = Counter()
        extract.extract_capture(conn, {"capture_id": "cap_x", "org_id": "org:가상상사", "bundle_path": "x"},
                                "수탁업체 위탁업무 가상물류 배송 가상콜", [{"frame": 0, "header_row": 0, "rows": rows}], counts)
        got = {r["to_name_raw"]: r["task"] for r in conn.execute("SELECT to_name_raw, task FROM claim")}
        self.assertEqual(got, {"가상물류": "배송", "가상콜": None})
        self.assertEqual(counts["rows_skipped_bulk_list"], 1)


class EffectiveDateTest(unittest.TestCase):
    def test_prefers_enforcement_over_announcement(self):
        from ppdb.rawtext import effective_date
        text = "개인정보 처리방침 공고 일자: 2026년 11월 25일\n개인정보 처리방침 시행 일자: 2026년 12월 01일\n"
        self.assertEqual(effective_date(text)[0], "2026-12-01")
        self.assertEqual(effective_date(text, "2026-11-30T00:00:00+00:00")[0], "2026-11-25")  # 수집일 이후 날짜는 쓰지 않는다
        self.assertEqual(effective_date("날짜 없음"), (None, None))


class VersionDiffTest(unittest.TestCase):
    def test_family_and_changes(self):
        from ppdb import changes
        self.assertEqual(changes.family("https://www.a.test/etc/privacy_230529.do"), changes.family("https://a.test/etc/privacy.do"))
        self.assertEqual(changes.family("https://a.test/view.do?seqNo=91"), changes.family("https://a.test/view.do"))
        fx = Fixture()
        try:
            v1 = TEXT.replace("가상물류\t배송", "가상물류\t배송\n가상옛업체\t보관") + "개인정보처리방침 시행일자 : 2023년 05월 29일\n"
            t1 = [dict(TABLES[0], rows=TABLES[0]["rows"] + [["가상옛업체", "보관"]])] + TABLES[1:]
            v2 = TEXT.replace("가상물류\t배송", "가상물류\t배송 및 반품") + "개인정보처리방침 시행일자 : 2026년 12월 01일\n"
            t2 = [dict(TABLES[0], rows=[["수탁업체", "위탁업무"], ["가상물류", "배송 및 반품"]])] + TABLES[1:]
            write_bundle(fx.root, "cap_v1", text=v1, tables=t1)
            write_bundle(fx.root, "cap_v2", text=v2, tables=t2)
            for cid, url in (("cap_v1", "https://a.test/etc/privacy_230529.do"), ("cap_v2", "https://a.test/etc/privacy.do")):
                meta_path = fx.root / "data/captures" / cid / "meta.json"
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                meta["requested_url"] = url
                meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
            conn = fx.connect()
            collect.load_bundles(conn, fx.root / "data/captures", fx.root)
            extract.run(conn, fx.root)
            changes.run(conn)
            got = {(r["to_name"], r["change_type"]) for r in changes.report(conn, "org:가상상사")}
            self.assertEqual(got, {("가상옛업체", "removed"), ("가상물류", "changed")})
            eff = {r[0]: r[1] for r in conn.execute("SELECT capture_id, effective_at FROM capture")}
            self.assertEqual(eff, {"cap_v1": "2023-05-29", "cap_v2": "2026-12-01"})
            from ppdb import query
            names = lambda **kw: sorted(r["to_name"] for r in query.relations(conn, "가상상사", "outgoing", **kw)["rows"]
                                        if r["kind"] == "outsourcing")
            self.assertIn("가상옛업체", names(effective_on="2024-01-01"))
            self.assertNotIn("가상옛업체", names(effective_on="2026-12-10"))
            self.assertNotIn("가상옛업체", names(as_of="2026-12-14"))  # 같은 계열의 최신 버전만 쓴다
            conn.close()
        finally:
            fx.close()


class AmbiguousHeaderTest(unittest.TestCase):
    def test_section_decides_kind(self):
        fx = Fixture()
        try:
            text = ("개인정보 처리방침\n5. 개인정보의 제3자 제공\n제공대상\n이용목적\n가상카드\t포인트\n"
                    "6. 수집한 개인정보의 위탁\n제공대상\n이용목적\n가상물류\t배송\n")
            tables = [{"frame": 0, "header_row": 0, "rows": [["제공대상", "개인정보 이용목적"], ["가상카드", "포인트"]]},
                      {"frame": 0, "header_row": 0, "rows": [["제공대상", "개인정보 이용목적"], ["가상물류", "배송"]]}]
            write_bundle(fx.root, text=text, tables=tables)
            conn = fx.connect()
            collect.load_bundles(conn, fx.root / "data/captures", fx.root)
            extract.run(conn, fx.root)
            kinds = dict(conn.execute("SELECT to_name_raw, kind FROM claim WHERE origin = 'extractor'").fetchall())
            self.assertEqual(kinds, {"가상카드": "third_party_provision", "가상물류": "outsourcing"})
            conn.close()
        finally:
            fx.close()


class CaseVerdictTest(unittest.TestCase):
    def test_verdict_order_and_service_scope(self):
        from ppdb import casestudy
        fx = Fixture()
        try:
            write_bundle(fx.root)
            write_bundle(fx.root, "cap_test0000000002", "org:가상무관",
                         "개인정보 처리방침\n처리 목적, 보유 기간, 파기, 정보주체, 보호책임자, 위탁\n수탁업체\t위탁업무\n가상다른\t배송\n",
                         [{"frame": 0, "header_row": 0, "rows": [["수탁업체", "위탁업무"], ["가상다른", "배송"]]}])
            write_bundle(fx.root, "cap_test0000000003", "org:가상플래닛",
                         "개인정보 처리방침\n처리 목적, 보유 기간, 파기, 정보주체, 보호책임자\n제3자 제공\n제공받는 자\t제공 목적\n가상역방향\t경품 배송\n",
                         [{"frame": 0, "header_row": 0, "rows": [["제공받는 자", "제공 목적"], ["가상역방향", "경품 배송"]]}])
            case_dir = fx.root / "case-studies/test"
            case_dir.mkdir(parents=True)
            rows = [("R1", "서비스A", ["가상상사"], "outsourcing"), ("R2", "다른서비스", ["가상상사"], "construction"),
                    ("R3", "없는서비스", ["없는기관"], "outsourcing"), ("R4", "처리", ["가상무관"], "outsourcing"),
                    ("R5", "후보", ["가상무관"], None), ("R6", "역방향만", ["가상역방향"], "partnership")]
            (case_dir / "case_claims.json").write_text(json.dumps({"subject": "가상플래닛", "rows": [
                {"id": i, "service": svc, "counterparties": cps, "kind": k, "relation": "-", "priority": None,
                 "direction": "counterparty_to_skp", "source_ref": "test"} for i, svc, cps, k in rows]},
                ensure_ascii=False), encoding="utf-8")
            conn = fx.connect()
            collect.load_bundles(conn, fx.root / "data/captures", fx.root)
            extract.run(conn, fx.root)
            self.assertEqual(casestudy.load(conn, "test", fx.root), 5)
            got = {r["id"]: r["verdict"] for r in casestudy.verdicts(conn, "test", fx.root)["rows"]}
            self.assertEqual(got, {"R1": "db_confirmed", "R2": "business_only", "R3": "collection_gap",
                                   "R4": "needs_internal_check", "R5": "business_only",
                                   "R6": "collection_gap"})  # 상대 방침 없음, 반대 방향 주장만 있음
            tl = casestudy.timeline(conn, "test", fx.root)
            by = {r["id"]: r["counterparties"][0] for r in tl["rows"]}
            self.assertEqual(set(by), {"R1", "R3", "R4"})  # 처리 관계 행만
            self.assertTrue(by["R1"]["versions"][0]["matched"] and by["R1"]["in_latest_version"])
            self.assertEqual((by["R3"]["versions"], by["R4"]["first_seen"]), ([], None))
            check_rows = casestudy.internal_checks(casestudy.verdicts(conn, "test", fx.root)["rows"], tl["rows"])
            checks = {c["id"]: c["items"] for c in check_rows}
            self.assertTrue(any("계약" in i for i in checks["R1"]))
            self.assertTrue(any("없는기관" in i for i in checks["R3"]))
            self.assertTrue(any("보류" in i for i in checks["R4"]))
            self.assertIn("# 가상플래닛", casestudy.render_timeline(tl, check_rows, "2026-01-01"))
            self.assertEqual(check.run_checks(conn, fx.root), [])
            conn.close()
        finally:
            fx.close()


class AssetsTest(unittest.TestCase):
    def test_domains_near_service_and_registered_domain(self):
        from ppdb import assets
        text = "가상돌봄\t가상망㈜\t서버운용 (https://care.example-a.co.kr/app)\n...\n다른서비스 other.example.com\n" + "\n" * 10 + "x.test.com"
        self.assertEqual(assets.text_domains(text, ["가상돌봄"], window=2), {"care.example-a.co.kr"})
        noisy = "가상돌봄\t가상콜\t상담\n사이버 상담: 홈페이지(www.counsel.test.com)\n"
        self.assertEqual(assets.text_domains(noisy, ["가상돌봄"], window=2, near=["가상망"]), set())
        self.assertEqual(assets.text_domains(text, ["가상돌봄"], window=2, near=["가상망"]), {"care.example-a.co.kr"})
        self.assertEqual(assets.registered_domain("a.b.example-a.co.kr"), "example-a.co.kr")
        self.assertEqual(assets.registered_domain("*.api.example.com"), "example.com")
        self.assertEqual(assets.service_keys("휴대폰 보험 (T 올케어플러스/분실파손)"), ["휴대폰 보험", "T 올케어플러스", "분실파손"])
        self.assertEqual(assets.service_keys("(서비스 열 없음)"), [])

    def test_subject_bands_from_three_seeds(self):
        from ppdb import assets
        own = {"asns": ["AS9644 SKTELECOM-NET-AS-KR - SK Telecom"]}
        hosts = {
            "a.other.test": {"ips": ["203.0.113.5"], "owners": [own], "sources": ["ct_org"], "ct_org": {"last": "2026-01-01"}},
            "old.other.test": {"ips": ["198.51.100.7"], "owners": [own], "sources": ["ct_org"], "ct_org": {"last": "2019-01-01"}},
            "www.reg.co.kr": {"ips": ["192.0.2.9"], "owners": [own], "sources": ["play"], "ct_org": None},
            "cdn.other.test": {"ips": ["203.0.114.1"], "owners": [{"asns": ["AS13335 CLOUDFLARENET"]}], "sources": ["ct_org"],
                               "ct_org": {"last": "2026-01-01"}},
            "inside.partner.test": {"ips": ["203.0.113.111"], "owners": [own], "sources": ["guess"], "ct_org": None},
            "outside.partner.test": {"ips": ["198.51.100.8"], "owners": [own], "sources": ["guess"], "ct_org": None},
            "leak.other.test": {"ips": ["10.1.2.3"], "owners": [], "sources": ["ct_org"], "ct_org": {"last": "2026-01-01"}},
        }
        bands = assets.build_bands(hosts, {"reg.co.kr": "에스케이 플래닛(주)"}, "2024-12-15")
        self.assertEqual(set(bands), {"203.0.113.0/24", "192.0.2.0/24"})  # 옛 인증서·CDN·사설 IP 제외
        self.assertEqual(hosts["www.reg.co.kr"]["seeds"], ["registrant"])
        self.assertEqual(hosts["inside.partner.test"]["band"], "203.0.113.0/24")
        self.assertIsNone(hosts["outside.partner.test"]["band"])
        self.assertTrue(hosts["leak.other.test"]["private_ip"])

    def test_name_siblings_get_grade_c(self):
        from ppdb import assets
        self.assertEqual(assets.core_name("stg-nuguadmin.happyconnect.co.kr"), ("happyconnect.co.kr", "nuguadmin"))
        self.assertEqual(assets.core_name("nuguadmin-download.happyconnect.co.kr"), ("happyconnect.co.kr", "nuguadmin"))
        own = {"asns": ["AS9644 SKTELECOM-NET-AS-KR - SK Telecom"]}
        cdn = {"asns": ["AS20940 AKAMAI-ASN1 Akamai International B.V."]}
        hosts = {
            "seed.partner.test": {"ips": ["203.0.113.5"], "owners": [own], "sources": ["ct_org"], "ct_org": {"last": "2026-01-01"}},
            "toolbox.partner.test": {"ips": ["203.0.113.111"], "owners": [own], "sources": ["guess"]},
            "toolbox-download.partner.test": {"ips": ["198.18.0.1"], "cnames": ["x.edgesuite.net"], "owners": [cdn], "sources": ["guess"]},
            "stg-toolbox.partner.test": {"ips": ["203.0.114.7"], "owners": [own], "sources": ["guess"]},
            "toolbox.other.test": {"ips": ["198.51.100.1"], "owners": [own], "sources": ["guess"]},
            "www-dev.partner.test": {"ips": ["198.51.100.2"], "owners": [own], "sources": ["guess"]},
            "lonely.partner.test": {"ips": ["203.0.112.9"], "owners": [own], "sources": ["guess"]},
        }
        assets.build_bands(hosts, {}, "2024-12-15")
        g = {h: v["grade"] for h, v in hosts.items()}
        self.assertEqual(g["seed.partner.test"], "A")
        self.assertEqual(g["toolbox.partner.test"], "B")
        self.assertEqual(g["toolbox-download.partner.test"], "C")      # CDN 뒤, 이름 형제
        self.assertIn("CDN", hosts["toolbox-download.partner.test"]["grade_reason"])
        self.assertEqual(g["stg-toolbox.partner.test"], "C")           # 이름 형제 + 인접 대역
        self.assertIsNone(g["toolbox.other.test"])                     # 등록 도메인이 다름
        self.assertIsNone(g["www-dev.partner.test"])                   # 흔한 이름
        self.assertEqual(g["lonely.partner.test"], "note")             # 인접 대역만

    def test_service_search_variants_and_operator(self):
        from ppdb import assets
        self.assertEqual(assets.query_variants("뮤직벨링"), ["뮤직벨링", "벨링"])
        self.assertEqual(assets.query_variants("V 컬러링"), ["V 컬러링", "컬러링"])
        text = "가상벨 콘텐츠 서비스는 컬러링 등 모바일 콘텐츠를 이용하실 수 있는 가상플래닛(주)의 모바일 서비스입니다."
        self.assertEqual(assets.operators(text), ["가상플래닛"])
        self.assertEqual(assets.operators("주식회사 가상망(이하 '회사')는"), ["가상망"])
        self.assertEqual(assets.operators("이 서비스는 고객의 편의를 위한 서비스"), [])
        self.assertEqual(assets.operators("본인은 동의합니다. <가상플래닛㈜ 귀중>"), ["가상플래닛"])
        self.assertEqual(assets.operators("가상플래닛㈜가 본인의 개인 정보를 수집·이용하는데"), ["가상플래닛"])

    def test_task_service_terms_and_alias_candidates(self):
        from ppdb import assets
        self.assertEqual(assets.task_service_terms("통화 부가서비스(VAS)류, 문자메시지(SMS)류, 스팸차단류, 소리샘류, 컬러링류 등 서비스의 운영"),
                         ["컬러링", "스팸차단", "소리샘"])
        self.assertEqual(assets.task_service_terms("가상알림 서비스 운영, 인프라 유지 보수"), ["가상알림"])
        self.assertTrue(assets.generic_service_column("이동전화, WCDMA, LPWA"))
        svcs = [{"counterparty": "가상유", "service": "뮤직가상벨"}, {"counterparty": "가상텔", "service": "V 가상컬러"},
                {"counterparty": "가상텔", "service": "가상컬러"}, {"counterparty": "가상텔", "service": "멤버십"},
                {"counterparty": "가상마트", "service": "가상마트 멤버십"}]
        search = {"hosts": {"policy.example.test": {"operator_subject": True,
                                                    "services": ["가상유 / 뮤직가상벨", "가상텔 / V 가상컬러"]}}}
        groups = [g["members"] for g in assets.service_alias_candidates(svcs, search)]
        self.assertIn(["가상유 / 뮤직가상벨", "가상텔 / V 가상컬러", "가상텔 / 가상컬러"], groups)
        self.assertFalse(any("가상마트 / 가상마트 멤버십" in g for g in groups))  # 흔한 단어 '멤버십'은 묶지 않는다

    def test_app_priority_prefers_small_or_stale(self):
        from ppdb.assets import app_priority, installs_floor, play_meta
        html = '<div>10만+</div><div>다운로드</div><div>업데이트 날짜</div><div>2021. 3. 5.</div>'
        m = play_meta(html)
        self.assertEqual(m, {"installs": "10만+", "updated": "2021-03-05"})
        self.assertEqual(installs_floor("1천+"), 1000)
        self.assertEqual(app_priority({"installs": "1천+", "updated": "2020-01-01"}, "2026-12-15")[0], 0)
        self.assertEqual(app_priority({"installs": "1천+", "updated": "2026-11-01"}, "2026-12-15")[1], "소규모")
        self.assertEqual(app_priority({"installs": "500만+", "updated": "2026-11-01"}, "2026-12-15")[0], 3)
        self.assertEqual(app_priority({"installs": "500만+", "updated": "2022-01-01"}, "2026-12-15")[1], "방치")

    def test_apk_hosts_skip_sdk_and_read_utf16(self):
        import io, tempfile, zipfile
        from pathlib import Path
        from ppdb.apk import apk_hosts
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.apk"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("classes.dex", b"\x00https://api.happylpg.com/v1\x00 firebaseio.com x.y.kr app.googleapis.com")
                z.writestr("resources.arsc", "stg.skplanet.co.kr".encode("utf-16-le"))
            self.assertEqual(sorted(apk_hosts(p)), ["api.happylpg.com", "stg.skplanet.co.kr"])
        from ppdb.apk import plausible_host
        self.assertFalse(plausible_host("appcompat.app"))
        self.assertFalse(plausible_host("com.skt.nn.com"))
        self.assertTrue(plausible_host("vas.sktelecom.com"))

    def test_package_prefixes_narrow_when_shared(self):
        from ppdb.assets import package_prefixes
        apps = {"a": {"app_id": "com.skplanet.ocb.locker", "developer": "에스케이플래닛(주)"},
                "b": {"app_id": "com.skt.skaf.OA00026910", "developer": "에스케이플래닛 (주)"},
                "c": {"app_id": "com.skt.sh", "developer": "SKTelecom"}}
        self.assertEqual(package_prefixes(apps), ["com.skplanet.", "com.skt.skaf."])

    def test_weak_band_registrant_only(self):
        from ppdb.assets import weak_band
        self.assertTrue(weak_band({"seed_hosts": {"creport.skplanet.co.kr": ["registrant"]}}))
        self.assertFalse(weak_band({"seed_hosts": {"a.x.kr": ["registrant"], "b.x.kr": ["registrant"]}}))
        self.assertFalse(weak_band({"seed_hosts": {"rbt.nate.com": ["cert"]}}))

    def test_guess_names_from_business_words(self):
        from ppdb import assets
        hints = {"subject_domains": ["example-p.test"], "affixes": ["admin"],
                 "rows": {"R1": {"tokens": ["happy"], "partner_domains": ["partner.test"]}}}
        names = {n for n, _, _ in assets.guess_names(hints)}
        self.assertTrue({"happy.example-p.test", "happy-admin.example-p.test", "admin.happy.example-p.test",
                         "admin.partner.test", "happy.partner.test"} <= names)


if __name__ == "__main__":
    unittest.main()

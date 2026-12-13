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


def write_bundle(root, capture_id="cap_test0000000001", org="org:가상상사"):
    bundle = root / "data/captures" / capture_id
    bundle.mkdir(parents=True)
    text = TEXT.encode("utf-8")
    tables = json.dumps(TABLES, ensure_ascii=False).encode("utf-8")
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


if __name__ == "__main__":
    unittest.main()

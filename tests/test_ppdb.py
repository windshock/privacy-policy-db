import json
import shutil
import sqlite3
import subprocess
import unittest

from helpers import Fixture

from ppdb import check, legacy, query, reviews
from ppdb.names import canonical_name
from ppdb.rawtext import classify, parse_header, source_url
from ppdb.util import LEGACY_JSON, ROOT

TABLES = ["organization", "org_alias", "document", "capture", "capture_artifact", "legacy_record", "claim",
          "evidence", "org_observation"]


def dump(conn):
    return {t: [tuple(r) for r in conn.execute(f"SELECT * FROM {t} ORDER BY 1, 2")] for t in TABLES}


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.conn = self.fx.connect()
        self.run_id, self.counts = legacy.import_legacy(self.conn, self.fx.json, self.fx.policies, None, self.fx.root)

    def tearDown(self):
        self.conn.close()
        self.fx.close()

    def claim(self, to_raw, from_name="가상상사"):
        return self.conn.execute("SELECT * FROM claim_detail WHERE to_name_raw = ? AND from_name = ?",
                                 (to_raw, from_name)).fetchone()

    def test_counts_and_skips(self):
        self.assertEqual(self.counts["items_skipped_self"], 1)
        self.assertEqual(self.counts["items_skipped_invalid_name"], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM claim").fetchone()[0], 7)
        self.assertEqual(check.run_checks(self.conn, self.fx.root), [])

    def test_mapping_rules(self):
        self.assertEqual(self.claim("가상물류 주식회사")["task_status"], "placeholder")
        self.assertIsNone(self.claim("가상물류 주식회사")["task"])
        self.assertEqual(self.claim("가상콜센터")["task"], "상담")
        sub = self.claim("가상재위탁")
        self.assertEqual((sub["kind"], sub["task"]), ("sub_outsourcing", None))
        only_purpose = self.claim("가상없음")
        self.assertEqual((only_purpose["purpose"], only_purpose["task_status"]), ("시스템 운영", "present"))
        tp = self.claim("가상카드")
        self.assertEqual((tp["kind"], tp["purpose"], tp["task_status"]), ("third_party_provision", None, "placeholder"))
        self.assertEqual(self.claim("가상물류 주식회사")["origin_detail"], "deep-extract")

    def test_sources_and_evidence(self):
        a = self.claim("가상물류 주식회사")
        self.assertEqual((a["source_url"], a["url_basis"], a["collected_at_kind"]),
                         ("https://example-a.test/privacy", "header", "unknown"))
        self.assertEqual(a["grade"], "primary_located")
        self.assertEqual(self.claim("가상콜센터")["grade"], "primary_unlocated")  # 원문에 두 번 나와 위치 미확정
        ev = self.conn.execute("SELECT locator_status FROM evidence e JOIN claim c USING (claim_id) "
                               "WHERE c.to_name_raw = '가상콜센터' AND c.from_org_id = 'org:가상상사'").fetchone()
        self.assertEqual(ev[0], "ambiguous")
        self.assertEqual(self.claim("가상없음")["grade"], "primary_unlocated")
        noise = self.claim("가상콜센터", "가상쇼핑")
        self.assertEqual((noise["url_basis"], noise["source_url"]), ("header_redirect", None))
        self.assertEqual(noise["doc_quality"], "not_policy")
        manual = self.claim("가상콜센터", "가상은행")
        self.assertEqual((manual["origin"], manual["grade"], manual["capture_id"]),
                         ("legacy_manual_entry", "no_primary", None))
        note = self.conn.execute("SELECT note, source_kind FROM legacy_record WHERE company_name = '가상은행'").fetchone()
        self.assertEqual(tuple(note), ("resub of 가상상사", "manual_entry"))

    def test_observations(self):
        rows = {(r["kind"], r["value"]) for r in self.conn.execute(
            "SELECT kind, value FROM org_observation WHERE org_id = 'org:가상물류'")}
        self.assertEqual(rows, {("domain", "logi.test"), ("dns_status", "alive"), ("zombie", "false")})

    def test_idempotent(self):
        before = dump(self.conn)
        legacy.import_legacy(self.conn, self.fx.json, self.fx.policies, None, self.fx.root)
        self.assertEqual(dump(self.conn), before)
        other = self.fx.connect("other.sqlite")
        legacy.import_legacy(other, self.fx.json, self.fx.policies, None, self.fx.root)
        self.assertEqual(dump(other), before)
        other.close()

    def test_bidirectional_query_reaches_same_claim(self):
        incoming = query.relations(self.conn, "가상콜센터", "incoming", include_low_quality=True)
        outgoing = query.relations(self.conn, "가상상사", "outgoing")
        shared = {r["claim_id"] for r in incoming["rows"]} & {r["claim_id"] for r in outgoing["rows"]}
        self.assertEqual(len(shared), 1)
        default = query.relations(self.conn, "가상콜센터", "incoming")
        self.assertEqual(default["excluded"]["low_quality"], 1)
        self.assertEqual(len(default["rows"]), 2)
        self.assertEqual(query.relations(self.conn, "없는회사")["found"], False)

    def test_review_flow_and_replay(self):
        claim_id = self.claim("가상물류 주식회사")["claim_id"]
        with self.assertRaises(reviews.ReviewError):
            reviews.record_review(self.conn, self.fx.reviews, claim_id, "verified", "tester", root=self.fx.root)
        with self.assertRaises(reviews.ReviewError):
            reviews.record_review(self.conn, self.fx.reviews, claim_id, "verified", "tester",
                                  quote="원문에 없는 문장", root=self.fx.root)
        reviews.record_review(self.conn, self.fx.reviews, claim_id, "verified", "tester",
                              quote="수탁업체: 가상물류 주식회사 / 업무: 배송", root=self.fx.root)
        status = lambda conn: conn.execute("SELECT status FROM claim_status WHERE claim_id = ?", (claim_id,)).fetchone()[0]
        self.assertEqual(status(self.conn), "verified")
        manual = self.claim("가상콜센터", "가상은행")["claim_id"]
        with self.assertRaises(reviews.ReviewError):
            reviews.record_review(self.conn, self.fx.reviews, manual, "verified", "tester", quote="x", root=self.fx.root)
        reviews.record_review(self.conn, self.fx.reviews, manual, "needs_review", "tester", note="원문 확보 필요",
                              root=self.fx.root)
        self.assertEqual(check.run_checks(self.conn, self.fx.root), [])
        self.assertEqual(len(self.fx.reviews.read_text(encoding="utf-8").splitlines()), 2)

        rebuilt = self.fx.connect("rebuilt.sqlite")
        legacy.import_legacy(rebuilt, self.fx.json, self.fx.policies, None, self.fx.root)
        self.assertEqual(reviews.replay(rebuilt, self.fx.reviews, self.fx.root), 2)
        self.assertEqual(status(rebuilt), "verified")
        self.assertEqual(check.run_checks(rebuilt, self.fx.root), [])
        rebuilt.close()

    def test_schema_rejects_verified_without_evidence(self):
        claim_id = self.claim("가상콜센터")["claim_id"]
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO review (claim_id, decision, reviewer, reviewed_at) "
                              "VALUES (?, 'verified', 't', 'now')", (claim_id,))

    def test_check_detects_tampered_raw(self):
        (self.fx.policies / "가상상사(주).txt").write_text("changed", encoding="utf-8")
        self.assertTrue(any(f.startswith("document_hash") for f in check.run_checks(self.conn, self.fx.root)))


class LocatorTest(unittest.TestCase):
    TEXT = "제3조 개인정보의 제3자 제공\n에스케이플래닛(주) 포인트 적립\n제4조 개인정보 처리의 위탁\nSK플래닛㈜ 행사 운영\n"

    def test_alias_variants_and_section_choice(self):
        self.assertIn("에스케이플래닛", legacy.name_variants("(주)SK플래닛"))
        status, start, _, quote = legacy.locate(self.TEXT, legacy.name_variants("SK플래닛"), "outsourcing")
        self.assertEqual((status, quote), ("ambiguous", "SK플래닛㈜ 행사 운영"))
        status, _, _, quote = legacy.locate(self.TEXT, legacy.name_variants("SK플래닛"), "third_party_provision")
        self.assertEqual(quote, "에스케이플래닛(주) 포인트 적립")
        self.assertEqual(legacy.locate(self.TEXT, ["없는이름"])[0], "not_found")


class RawTextTest(unittest.TestCase):
    def test_header_and_quality(self):
        from helpers import POLICY_A, POLICY_NOISE
        self.assertEqual(source_url(parse_header(POLICY_A)), ("https://example-a.test/privacy", "header"))
        self.assertEqual(source_url(parse_header(POLICY_NOISE)), (None, "header_redirect"))
        self.assertEqual(classify(POLICY_A)[0], "policy")
        self.assertEqual(classify(POLICY_NOISE)[0], "not_policy")
        self.assertEqual(classify("404 Not Found\n요청하신 페이지를 찾을 수 없습니다")[0], "error_page")
        excerpt = "[통합 개인정보 처리위탁 수탁사 목록]\n" + "".join(f"- 가상{i}: 업무{i}\n" for i in range(6))
        quality, basis = classify(excerpt)
        self.assertEqual(quality, "unknown")
        self.assertIn("trustee_list_excerpt", basis)


@unittest.skipUnless(shutil.which("node") and LEGACY_JSON.exists(), "node 또는 레거시 데이터 없음")
class NameParityTest(unittest.TestCase):
    def test_matches_js_on_dataset_names(self):
        records = json.loads(LEGACY_JSON.read_text(encoding="utf-8"))
        names = sorted({r["company_name"] for r in records} |
                       {i.get("trustee") or "" for r in records for i in r["data_outsourcing"]} |
                       {i.get("recipient") or "" for r in records for i in r["third_party_provision"]} |
                       {"(주)가상_1.txt", "가상\u00a0회사", "가나_다\n라", "주식회사 수탁사", "\ufeff가상"})
        script = ("const {canonicalName}=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d);"
                  "process.stdin.on('end',()=>console.log(JSON.stringify(JSON.parse(s).map(canonicalName))));")
        out = subprocess.run(["node", "-e", script, str(ROOT / "scripts/lib/companyName.js")],
                             input=json.dumps(names), capture_output=True, text=True, check=True).stdout
        js = json.loads(out)
        diffs = [(n, j, canonical_name(n)) for n, j in zip(names, js) if j != canonical_name(n)]
        self.assertEqual(diffs, [])
        self.assertGreater(len(names), 1000)


if __name__ == "__main__":
    unittest.main()

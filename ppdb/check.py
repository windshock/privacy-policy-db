"""DB 무결성 검사. 실패 항목 목록을 돌려준다(빈 목록이면 통과)."""
import json
from pathlib import Path

from .legacy import name_variants
from .util import ROOT, sha256_bytes


def run_checks(conn, root: Path = ROOT, verify_files: bool = True):
    failures = []

    def fail(name, detail):
        failures.append(f"{name}: {detail}")

    if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        fail("integrity_check", "SQLite integrity_check 실패")
    fk = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk:
        fail("foreign_key_check", f"{len(fk)}건, 예: {tuple(fk[0])}")

    orphan = conn.execute("SELECT COUNT(*) FROM claim WHERE capture_id IS NULL AND legacy_record_id IS NULL "
                          "AND source_ref IS NULL").fetchone()[0]
    if orphan:
        fail("claim_source", f"출처 없는 주장 {orphan}건")
    no_ev = conn.execute("SELECT COUNT(*) FROM claim c WHERE c.origin LIKE 'legacy_%' AND NOT EXISTS "
                         "(SELECT 1 FROM evidence e WHERE e.claim_id = c.claim_id)").fetchone()[0]
    if no_ev:
        fail("claim_evidence", f"근거 행이 없는 레거시 주장 {no_ev}건")
    mismatch = conn.execute("SELECT COUNT(*) FROM claim c JOIN legacy_record r ON r.record_id = c.legacy_record_id "
                            "WHERE c.capture_id IS NOT r.capture_id").fetchone()[0]
    if mismatch:
        fail("claim_capture", f"레거시 레코드와 캡처가 다른 주장 {mismatch}건")
    bad_verified = conn.execute(
        "SELECT COUNT(*) FROM review r JOIN evidence e ON e.evidence_id = r.evidence_id "
        "WHERE r.decision = 'verified' AND e.claim_id != r.claim_id").fetchone()[0]
    if bad_verified:
        fail("review_evidence", f"다른 주장의 근거로 verified 처리된 검토 {bad_verified}건")

    for run in conn.execute("SELECT run_id, counts_json FROM import_run WHERE kind = 'legacy_json'"):
        counts = json.loads(run["counts_json"] or "{}")
        expected = (counts.get("items_data_outsourcing", 0) + counts.get("items_third_party_provision", 0)
                    - counts.get("items_skipped_self", 0) - counts.get("items_skipped_invalid_name", 0))
        actual = conn.execute("SELECT COUNT(*) FROM claim WHERE run_id = ?", (run["run_id"],)).fetchone()[0]
        if expected != actual:
            fail("legacy_counts", f"{run['run_id']}: 기대 {expected}, 적재 {actual}")

    if verify_files:
        texts = {}
        for doc in conn.execute("SELECT sha256, raw_path FROM document"):
            path = root / doc["raw_path"]
            if not path.is_file():
                fail("document_file", f"원문 없음 {doc['raw_path']}")
                continue
            data = path.read_bytes()
            if sha256_bytes(data) != doc["sha256"]:
                fail("document_hash", f"해시 불일치 {doc['raw_path']}")
            texts[doc["sha256"]] = data.decode("utf-8")
        bad = 0
        for row in conn.execute("SELECT e.evidence_id, e.char_start, e.char_end, c.to_name_raw, cap.sha256 "
                                "FROM evidence e JOIN claim c ON c.claim_id = e.claim_id "
                                "JOIN capture cap ON cap.capture_id = e.capture_id "
                                "WHERE e.char_start IS NOT NULL AND e.method NOT LIKE 'manual%'"):
            text = texts.get(row["sha256"])
            span = text[row["char_start"]:row["char_end"]] if text else None
            if span not in name_variants(row["to_name_raw"]):
                bad += 1
        if bad:
            fail("evidence_span", f"원문 위치가 상대 이름과 맞지 않는 근거 {bad}건")
        bad = 0
        for row in conn.execute("SELECT e.char_start, e.char_end, e.quote, cap.sha256 FROM evidence e "
                                "JOIN capture cap ON cap.capture_id = e.capture_id "
                                "WHERE e.char_start IS NOT NULL AND e.method LIKE 'manual%'"):
            text = texts.get(row["sha256"])
            if not text or text[row["char_start"]:row["char_end"]] != row["quote"]:
                bad += 1
        if bad:
            fail("manual_evidence_span", f"인용문과 원문 위치가 맞지 않는 수동 근거 {bad}건")
    return failures

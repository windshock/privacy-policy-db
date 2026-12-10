"""검토 기록. DB는 재생성되므로 모든 검토를 data/reviews/reviews.jsonl에도 추가하고, 빌드 때 재적용한다."""
import json
from datetime import datetime, timezone
from pathlib import Path

from .util import ROOT, stable_id

DECISIONS = ("verified", "rejected", "needs_review")


class ReviewError(ValueError):
    pass


def _manual_evidence(conn, claim, quote: str, root: Path):
    """검토자가 준 인용문을 주장의 원문에서 찾아 근거 행을 만든다."""
    if not claim["capture_id"]:
        raise ReviewError("원문 캡처가 없는 주장에는 인용 근거를 만들 수 없다")
    doc = conn.execute("SELECT d.raw_path FROM capture c JOIN document d ON d.sha256 = c.sha256 "
                       "WHERE c.capture_id = ?", (claim["capture_id"],)).fetchone()
    text = (root / doc["raw_path"]).read_text(encoding="utf-8")
    start = text.find(quote)
    if start < 0:
        raise ReviewError("인용문이 원문에 그대로 없다. 원문에서 복사한 문자열을 넣는다")
    evidence_id = stable_id("ev", claim["claim_id"], "manual_review", quote)
    status = "exact" if text.find(quote, start + 1) < 0 else "ambiguous"
    conn.execute("INSERT OR IGNORE INTO evidence (evidence_id, claim_id, capture_id, quote, char_start, char_end, "
                 "locator_status, method) VALUES (?, ?, ?, ?, ?, ?, ?, 'manual_review')",
                 (evidence_id, claim["claim_id"], claim["capture_id"], quote, start, start + len(quote), status))
    return evidence_id


def apply_review(conn, entry: dict, root: Path = ROOT):
    claim = conn.execute("SELECT claim_id, capture_id FROM claim WHERE claim_id = ?", (entry["claim_id"],)).fetchone()
    if not claim:
        raise ReviewError(f"주장이 없다: {entry['claim_id']}")
    if entry["decision"] not in DECISIONS:
        raise ReviewError(f"판정은 {', '.join(DECISIONS)} 중 하나다")
    evidence_id = entry.get("evidence_id")
    if entry.get("quote"):
        evidence_id = _manual_evidence(conn, claim, entry["quote"], root)
    if evidence_id:
        owner = conn.execute("SELECT claim_id FROM evidence WHERE evidence_id = ?", (evidence_id,)).fetchone()
        if not owner or owner["claim_id"] != claim["claim_id"]:
            raise ReviewError("근거가 없거나 다른 주장의 근거다")
    if entry["decision"] == "verified":
        located = conn.execute("SELECT locator_status FROM evidence WHERE evidence_id = ?",
                               (evidence_id,)).fetchone() if evidence_id else None
        if not located or located["locator_status"] not in ("exact", "ambiguous"):
            raise ReviewError("verified에는 원문 위치가 확인된 근거(--quote 또는 --evidence)가 필요하다")
    conn.execute("INSERT INTO review (claim_id, decision, reviewer, reviewed_at, evidence_id, note) "
                 "VALUES (?, ?, ?, ?, ?, ?)",
                 (claim["claim_id"], entry["decision"], entry["reviewer"], entry["reviewed_at"], evidence_id,
                  entry.get("note")))
    return evidence_id


def record_review(conn, log_path: Path, claim_id, decision, reviewer, quote=None, evidence_id=None, note=None,
                  root: Path = ROOT):
    entry = {"claim_id": claim_id, "decision": decision, "reviewer": reviewer,
             "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "evidence_id": evidence_id, "quote": quote, "note": note}
    entry = {k: v for k, v in entry.items() if v is not None}
    with conn:
        evidence = apply_review(conn, entry, root)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return evidence


def replay(conn, log_path: Path, root: Path = ROOT):
    if not log_path.exists():
        return 0
    n = 0
    with conn:
        for line_no, line in enumerate(log_path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                apply_review(conn, json.loads(line), root)
            except ReviewError as exc:
                raise ReviewError(f"{log_path}:{line_no}: {exc}") from exc
            n += 1
    return n

"""DB 현황 보고서(수집·품질·주장·근거)."""
import re
from collections import Counter


def collect_stats(conn):
    q = lambda sql, *a: conn.execute(sql, a).fetchall()
    caps = q("SELECT c.method, c.status, c.failure_reason, d.doc_quality, c.org_id, c.effective_at FROM capture c "
             "LEFT JOIN document d ON d.sha256 = c.sha256")
    new = [c for c in caps if c["method"] != "legacy"]
    legacy = [c for c in caps if c["method"] == "legacy"]

    def reason(r):
        m = re.search(r"HTTP \d+|ERR_[A-Z_]+|TimeoutError|빈 본문", r or "")
        return m.group(0) if m else (r or "-")[:40]

    claims = q("SELECT origin, extractor_version, kind, task_status FROM claim")
    ev = q("SELECT c.origin, e.locator_status FROM evidence e JOIN claim c ON c.claim_id = e.claim_id")
    status = Counter(r["status"] for r in q("SELECT status FROM claim_status"))
    return {
        "captures_new": len(new), "captures_new_ok": sum(c["status"] == "ok" for c in new),
        "orgs_new_ok": len({c["org_id"] for c in new if c["status"] == "ok"}),
        "orgs_legacy": len({c["org_id"] for c in legacy}),
        "orgs_both": len({c["org_id"] for c in new if c["status"] == "ok"} & {c["org_id"] for c in legacy}),
        "failures": Counter(reason(c["failure_reason"]) for c in new if c["status"] == "failed").most_common(),
        "quality_new": Counter(c["doc_quality"] for c in new if c["status"] == "ok").most_common(),
        "quality_legacy": Counter(c["doc_quality"] for c in legacy).most_common(),
        "effective_new": f"{sum(bool(c['effective_at']) for c in new if c['status'] == 'ok')}/{sum(c['status'] == 'ok' for c in new)}",
        "effective_legacy": f"{sum(bool(c['effective_at']) for c in legacy)}/{len(legacy)}",
        "claims_by_origin": Counter((c["origin"], c["extractor_version"] or "-") for c in claims).most_common(),
        "claims_by_kind_new": Counter(c["kind"] for c in claims if c["origin"] == "extractor").most_common(),
        "task_filled": {o: f"{sum(c['task_status'] == 'present' for c in claims if c['origin'] == o)}/"
                           f"{sum(c['origin'] == o for c in claims)}" for o in ("extractor", "legacy_parser_v3")},
        "evidence": {o: Counter(e["locator_status"] for e in ev if e["origin"] == o).most_common()
                     for o in ("extractor", "legacy_parser_v3")},
        "review_status": status.most_common(),
        "change_candidates": Counter(r["change_type"] for r in q("SELECT change_type FROM change_candidate")).most_common(),
    }


def render(s, date):
    fmt = lambda pairs: ", ".join(f"`{k}` {v}" for k, v in pairs) or "-"
    return "\n".join([
        f"# DB 현황 ({date})", "", "생성: `python3 -m ppdb stats`. 모든 주장은 검토 전 `candidate`다.", "",
        "## 수집", "",
        "| 항목 | 새 수집기 | 레거시 |", "|---|---|---|",
        f"| 캡처(성공/전체) | {s['captures_new_ok']}/{s['captures_new']} | - |",
        f"| 원문이 있는 조직 | {s['orgs_new_ok']} | {s['orgs_legacy']} |",
        f"| 시행일 후보가 있는 캡처 | {s['effective_new']} | {s['effective_legacy']} |",
        f"| 문서 품질 | {fmt(s['quality_new'])} | {fmt(s['quality_legacy'])} |", "",
        f"두 쪽 모두 원문이 있는 조직: {s['orgs_both']}. 새 수집 실패 사유: {fmt(s['failures'])} (차단·캡차는 우회하지 않았다).", "",
        "## 주장", "",
        f"- 출처별: " + ", ".join(f"`{o}/{v}` {n}" for (o, v), n in s["claims_by_origin"]),
        f"- 새 추출 주장 유형: {fmt(s['claims_by_kind_new'])}",
        f"- 업무·목적이 채워진 주장: 새 추출 {s['task_filled']['extractor']}, 레거시 {s['task_filled']['legacy_parser_v3']}",
        f"- 근거 위치: 새 추출 {fmt(s['evidence']['extractor'])}; 레거시 {fmt(s['evidence']['legacy_parser_v3'])}",
        f"- 검토 상태: {fmt(s['review_status'])}",
        f"- 버전 변경 후보: {fmt(s['change_candidates'])}", ""])

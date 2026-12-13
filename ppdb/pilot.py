"""3단계 시범 수집: 대상 선정(결정적)과 레거시 대비 보고서."""
import hashlib
import json
from collections import Counter
from pathlib import Path

from .names import canonical_name
from .util import ROOT


def _sectors(root: Path):
    path = root / "data/domain-resolution/results.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    return {f"org:{canonical_name(r['company'])}": r.get("sector") or "unknown" for r in rows if canonical_name(r["company"])}


def select(conn, root: Path = ROOT, per_sector=8, noisy=5, rendered=10):
    """섹터별 per_sector개 + 레거시 원문이 방침이 아니었던 조직 noisy개 + 렌더링 탐색으로만 찾은 조직 rendered개."""
    sectors = _sectors(root)
    key = lambda org: hashlib.sha1(org.encode("utf-8")).hexdigest()
    sources = conn.execute("SELECT org_id, url, note FROM policy_source WHERE discovered_via = 'footer_link' "
                           "AND status = 'active' ORDER BY org_id, url").fetchall()
    first_url, rendered_orgs = {}, set()
    for s in sources:
        first_url.setdefault(s["org_id"], s["url"])
        if "(rendered)" in (s["note"] or ""):
            rendered_orgs.add(s["org_id"])
    legacy = {r["org_id"] for r in conn.execute("SELECT DISTINCT org_id FROM capture WHERE method = 'legacy'")}
    noisy_orgs = {r["org_id"] for r in conn.execute(
        "SELECT DISTINCT c.org_id FROM capture c JOIN document d ON d.sha256 = c.sha256 "
        "WHERE c.method = 'legacy' AND d.doc_quality IN ('not_policy', 'error_page')")}
    chosen, picked = [], set()

    def take(org, reason):
        if org not in picked and org in first_url:
            picked.add(org)
            chosen.append({"org_id": org, "sector": sectors.get(org, "unknown"), "url": first_url[org], "reason": reason})

    for org in sorted((o for o in noisy_orgs if o in first_url), key=key)[:noisy]:
        take(org, "legacy_not_policy")
    for org in sorted((o for o in rendered_orgs if o not in picked), key=key)[:rendered]:
        take(org, "rendered_discovery_only")
    for sector in sorted({sectors.get(o, "unknown") for o in first_url}):
        pool = sorted((o for o in first_url if sectors.get(o, "unknown") == sector and o in legacy and o not in picked), key=key)
        for org in pool[:per_sector]:
            take(org, f"sector:{sector}")
    return chosen


def report(conn, pilot: dict, root: Path = ROOT):
    rows = []
    for item in pilot["selected"]:
        org = item["org_id"]
        cap = conn.execute("SELECT c.*, d.doc_quality FROM capture c LEFT JOIN document d ON d.sha256 = c.sha256 "
                           "WHERE c.org_id = ? AND c.method = 'playwright' AND c.source_url = ? "
                           "ORDER BY c.collected_at DESC LIMIT 1", (org, item["url"])).fetchone()
        new_claims = conn.execute("SELECT kind, task_status FROM claim WHERE capture_id = ?",
                                  (cap["capture_id"],)).fetchall() if cap else []
        relation_tables = 0
        if cap and cap["status"] == "ok":
            counts = Counter(json.loads(c["origin_detail"]).get("table") for c in
                             conn.execute("SELECT origin_detail FROM claim WHERE capture_id = ?", (cap["capture_id"],)))
            relation_tables = len(counts)
        legacy_q = [r["doc_quality"] for r in conn.execute(
            "SELECT d.doc_quality FROM capture c JOIN document d ON d.sha256 = c.sha256 WHERE c.org_id = ? AND c.method = 'legacy'",
            (org,))]
        legacy_claims = conn.execute("SELECT task_status FROM claim WHERE from_org_id = ? AND origin = 'legacy_parser_v3'",
                                     (org,)).fetchall()
        rows.append({
            **item, "captured": bool(cap), "status": cap["status"] if cap else "not_collected",
            "failure_reason": cap["failure_reason"] if cap else None, "doc_quality": cap["doc_quality"] if cap else None,
            "relation_tables": relation_tables, "claims": len(new_claims),
            "claims_with_task": sum(c["task_status"] == "present" for c in new_claims),
            "legacy_doc_quality": legacy_q, "legacy_claims": len(legacy_claims),
            "legacy_claims_with_task": sum(c["task_status"] == "present" for c in legacy_claims),
        })
    ok = [r for r in rows if r["status"] == "ok"]
    with_legacy = [r for r in rows if r["legacy_doc_quality"]]
    summary = {
        "selected": len(rows), "captured_ok": len(ok),
        "failures": dict(Counter(r["failure_reason"] for r in rows if r["status"] == "failed")),
        "new_policy_ratio": f"{sum(r['doc_quality'] in ('policy', 'policy_with_noise') for r in ok)}/{len(ok)}",
        "legacy_policy_ratio": f"{sum(any(q in ('policy', 'policy_with_noise') for q in r['legacy_doc_quality']) for r in with_legacy)}/{len(with_legacy)}",
        "orgs_with_relation_table": f"{sum(r['relation_tables'] > 0 for r in ok)}/{len(ok)}",
        "new_claims": sum(r["claims"] for r in ok), "new_claims_with_task": sum(r["claims_with_task"] for r in ok),
        "legacy_claims": sum(r["legacy_claims"] for r in rows),
        "legacy_claims_with_task": sum(r["legacy_claims_with_task"] for r in rows),
    }
    return {"pilot": pilot.get("name"), "summary": summary, "rows": rows}


def render(result, date) -> str:
    s = result["summary"]
    esc = lambda v: str(v if v is not None else "").replace("|", "/")
    lines = [f"# 시범 수집 결과 ({date})", "",
             "생성: `python3 -m ppdb pilot report`. 대상 목록은 `data/discovery/pilot-*.json`이다.", "",
             "| 항목 | 새 수집기 | 레거시 |", "|---|---|---|",
             f"| 대상 / 캡처 성공 | {s['selected']} / {s['captured_ok']} | - |",
             f"| 방침 문서 비율 | {s['new_policy_ratio']} | {s['legacy_policy_ratio']} (레거시 원문이 있는 조직) |",
             f"| 관계 표에서 주장이 나온 조직 | {s['orgs_with_relation_table']} | 표 구조 없음 |",
             f"| 관계 주장 / 업무·목적이 채워진 주장 | {s['new_claims']} / {s['new_claims_with_task']} | "
             f"{s['legacy_claims']} / {s['legacy_claims_with_task']} |", "",
             "실패 사유: " + (", ".join(f"{k} {v}" for k, v in s["failures"].items()) or "없음"), "",
             "| 조직 | 선정 이유 | 상태 | 품질 | 관계 표 | 주장(업무 있음) | 레거시 품질 | 레거시 주장(업무 있음) |",
             "|---|---|---|---|---|---|---|---|"]
    for r in result["rows"]:
        lines.append(f"| {r['org_id'][4:]} | {r['reason']} | {r['status']}{' ' + esc(r['failure_reason']) if r['failure_reason'] else ''} | "
                     f"{esc(r['doc_quality'])} | {r['relation_tables']} | {r['claims']}({r['claims_with_task']}) | "
                     f"{', '.join(r['legacy_doc_quality']) or '-'} | {r['legacy_claims']}({r['legacy_claims_with_task']}) |")
    lines += ["", "레거시 주장 수는 같은 조직의 모든 레거시 레코드 합계이고, 새 수집은 시범 URL 한 건 기준이다. "
              "따라서 주장 수 자체보다 업무·목적 기재율과 방침 문서 비율을 비교한다.", ""]
    return "\n".join(lines)

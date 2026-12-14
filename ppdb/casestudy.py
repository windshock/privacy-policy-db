"""수동 조사 사례(case-studies/<name>/case_claims.json)를 service·manual_research 주장으로 적재하고 사례 판정을 만든다.

판정은 DB 상태에서 계산하는 파생물이다. 공개 근거만으로 보안관리 누락을 확정하지 않는다.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from .legacy import ensure_org, name_variants
from .names import canonical_name
from .util import ROOT, stable_id

VERDICTS = ("db_confirmed", "parsing_gap", "business_only", "needs_internal_check", "collection_gap")


def case_path(name: str, root: Path = ROOT) -> Path:
    return root / "case-studies" / name / "case_claims.json"


def load(conn, name: str, root: Path = ROOT):
    path = case_path(name, root)
    if not path.exists():
        return 0
    case = json.loads(path.read_text(encoding="utf-8"))
    run_id = f"case:{name}"
    subject = ensure_org(conn, case["subject"], f"case:{name}")
    n = 0
    with conn:
        conn.execute("INSERT OR IGNORE INTO import_run (run_id, kind, input_path, tool_version, started_at) "
                     "VALUES (?, 'case_study', ?, 'casestudy-v1', ?)",
                     (run_id, path.relative_to(root).as_posix(), datetime.now(timezone.utc).isoformat(timespec="seconds")))
        for row in case["rows"]:
            service_id = f"svc:{name}:{row['id']}"
            conn.execute("INSERT OR IGNORE INTO service (service_id, name, operator_org_id, note) VALUES (?, ?, ?, ?)",
                         (service_id, row["service"], None, f"{row['relation']} ({row['source_ref']})"))
            for a in row.get("assets", []):
                asset_id = stable_id("ast", a["type"], a["value"])
                conn.execute("INSERT OR IGNORE INTO asset (asset_id, type, value, developer) VALUES (?, ?, ?, ?)",
                             (asset_id, a["type"], a["value"], a.get("developer")))
                conn.execute("INSERT OR IGNORE INTO service_asset (service_id, asset_id) VALUES (?, ?)", (service_id, asset_id))
            if not row["kind"]:
                continue  # SKP 관계가 확인되지 않은 후보는 주장으로 만들지 않는다
            for cp in row["counterparties"]:
                other = ensure_org(conn, cp, f"case:{name}")
                src, dst = (subject, other) if row["direction"] == "skp_to_counterparty" else (other, subject)
                conn.execute(
                    "INSERT OR IGNORE INTO claim (claim_id, run_id, from_org_id, to_org_id, to_name_raw, kind, task, "
                    "task_status, origin, origin_detail, source_ref) VALUES (?, ?, ?, ?, ?, ?, ?, 'present', "
                    "'manual_research', ?, ?)",
                    (stable_id("clm", run_id, row["id"], cp), run_id, src, dst, dst[4:], row["kind"], row["relation"],
                     json.dumps({"case_row": row["id"], "service": row["service"], "priority": row["priority"]},
                                ensure_ascii=False), row["source_ref"]))
                n += 1
    return n


def _policy_mentions(conn, org_id, subject_names, root):
    """조직의 수집된 방침 원문(품질 미달 제외)에 대상 이름이 나오는지. (원문 수, 언급 원문 수)"""
    docs = conn.execute("SELECT DISTINCT d.raw_path FROM capture c JOIN document d ON d.sha256 = c.sha256 "
                        "WHERE c.org_id = ? AND c.status = 'ok' AND d.doc_quality NOT IN "
                        "('not_policy', 'error_page', 'wrong_company')", (org_id,)).fetchall()
    hits = sum(1 for d in docs if any(v in (root / d["raw_path"]).read_text(encoding="utf-8") for v in subject_names))
    return len(docs), hits


def verdicts(conn, name: str, root: Path = ROOT, today: str = None):
    from datetime import date as _date
    from .query import effective_captures, latest_captures
    today = today or _date.today().isoformat()
    in_force = effective_captures(conn, today) | latest_captures(conn, today)
    case = json.loads(case_path(name, root).read_text(encoding="utf-8"))
    subject = f"org:{canonical_name(case['subject'])}"
    subject_names = name_variants(case["subject"])
    out = []
    for row in case["rows"]:
        per_cp = []
        for cp in row["counterparties"]:
            org = f"org:{canonical_name(cp)}"
            evidence = conn.execute(
                "SELECT d.claim_id, d.kind, d.status, d.origin, d.task, d.purpose, d.collected_at, d.source_url, "
                "d.origin_detail, d.from_org_id, d.capture_id, d.effective_at FROM claim_detail d WHERE d.origin != 'manual_research' AND "
                "((d.from_org_id = ? AND d.to_org_id = ?) OR (d.from_org_id = ? AND d.to_org_id = ?))",
                (org, subject, subject, org)).fetchall()
            via = [r for r in conn.execute(
                "SELECT d.claim_id, d.kind, d.status, d.origin, d.task, d.purpose, d.collected_at, d.source_url, "
                "d.origin_detail, d.from_org_id, d.capture_id, d.effective_at FROM claim_detail d WHERE d.kind = 'sub_outsourcing' AND d.from_org_id = ? "
                "AND json_extract(d.origin_detail, '$.parent') IS NOT NULL", (org,))
                   if canonical_name(json.loads(r["origin_detail"]).get("parent")) == canonical_name(case["subject"])]
            docs, mentions = _policy_mentions(conn, org, subject_names, root)
            forward_from = subject if row["direction"] == "skp_to_counterparty" else org
            reverse = [c for c in evidence if c["from_org_id"] != forward_from]
            # 사례 방향과 반대인 주장(예: SKP 방침이 상대에게 제공)은 다른 관계일 수 있어 판정에 쓰지 않는다
            claims = [c for c in evidence if c["from_org_id"] == forward_from] + via
            services = [json.loads(c["origin_detail"]).get("service") for c in claims
                        if c["origin_detail"] and c["origin_detail"].startswith("{")]
            keys = [k.split(" (")[0].strip() for k in row["service"].split(" / ")]
            service_hits = [c for c, svc in zip([c for c in claims if c["origin_detail"] and c["origin_detail"].startswith("{")],
                                                services) if svc and any(k and k in svc for k in keys)]
            # 상대 방침이 서비스별로 수탁자를 적는 경우(서비스 열이 있음)에는 서비스명이 맞아야 관계를 확인한 것으로 본다.
            service_scoped = any(services)
            if claims and (service_hits or not service_scoped):
                verdict = "db_confirmed"
            elif claims:
                verdict = "business_only" if row["kind"] in (None, "construction", "partnership") else "needs_internal_check"
            elif docs and mentions:
                verdict = "parsing_gap"
            elif docs:
                verdict = "business_only" if row["kind"] in (None, "construction", "partnership") else "needs_internal_check"
            else:
                verdict = "collection_gap"
            per_cp.append({
                "counterparty": cp, "org_id": org, "verdict": verdict, "policy_docs": docs, "docs_naming_subject": mentions,
                "claims": len(claims), "reverse_claims": len(reverse), "service_scoped": service_scoped,
                "in_current_version": any(c["capture_id"] in in_force for c in (service_hits or claims)) if claims else None,
                "last_seen_effective": max((c["effective_at"] or "" for c in (service_hits or claims)), default="") or None,
                "verified": sum(c["status"] == "verified" for c in claims),
                "service_matched_claims": len(service_hits),
                "latest_collected_at": max((c["collected_at"] or "" for c in claims), default=None) or None,
                "examples": [{"claim_id": c["claim_id"], "kind": c["kind"], "task_or_purpose": (c["task"] or c["purpose"] or "")[:120],
                              "source_url": c["source_url"], "collected_at": c["collected_at"]}
                             for c in (service_hits or claims)[:3]],
            })
        rank = {v: i for i, v in enumerate(VERDICTS)}
        best = min(per_cp, key=lambda p: rank[p["verdict"]]) if per_cp else None
        out.append({"id": row["id"], "service": row["service"], "kind": row["kind"], "relation": row["relation"],
                    "priority": row["priority"], "source_ref": row["source_ref"],
                    "verdict": best["verdict"] if best else "collection_gap", "counterparties": per_cp})
    shared = []
    for a in conn.execute("SELECT a.asset_id, a.type, a.value, a.developer, group_concat(s.service_id, ' ') AS services "
                          "FROM asset a JOIN service_asset sa ON sa.asset_id = a.asset_id JOIN service s ON s.service_id = sa.service_id "
                          "WHERE s.service_id LIKE ? GROUP BY a.asset_id HAVING COUNT(*) > 1", (f"svc:{name}:%",)):
        shared.append({"asset": a["value"], "type": a["type"], "developer": a["developer"],
                       "rows": [sid.split(":")[-1] for sid in a["services"].split()]})
    by_row = {}
    for r in conn.execute("SELECT s.service_id, a.type, a.value FROM service_asset sa JOIN asset a ON a.asset_id = sa.asset_id "
                          "JOIN service s ON s.service_id = sa.service_id WHERE s.service_id LIKE ?", (f"svc:{name}:%",)):
        by_row.setdefault(r["service_id"].split(":")[-1], []).append(f"{r['type']}:{r['value']}")
    for row in out:
        row["assets"] = sorted(by_row.get(row["id"], []))
    return {"subject": case["subject"], "rows": out, "shared_assets": shared}


def render(result, date: str) -> str:
    esc = lambda v: str(v or "").replace("|", "/").replace("\n", " ")
    lines = [f"# {result['subject']} 사례 판정 ({date})", "",
             "생성: `python3 -m ppdb case-report skplanet`. 수동 조사 행마다 DB의 공개 방침 근거를 대조한 결과다.", "",
             "판정 순서: `db_confirmed`(수집 원문에 관계 주장 있음) → `parsing_gap`(원문에 이름은 있으나 주장 없음) → "
             "`business_only`(원문 수집됨, 이름 없음, 구축·협력 관계) / `needs_internal_check`(원문 수집됨, 이름 없음, 처리 관계) → "
             "`collection_gap`(상대 기관 방침 미수집). 기관이 여럿이면 가장 강한 판정을 행 판정으로 쓴다. "
             "상대 방침이 서비스별로 수탁자를 적으면(예: SKT) 서비스명이 맞는 주장이 있어야 `db_confirmed`다.", "",
             "**`db_confirmed`도 현재 계약이나 운영 책임을 확정하지 않는다.** 수집 시점의 방침 기재만 뜻한다. "
             "내부 자산대장·계약 확인은 별도로 필요하다.", "",
             "| ID | 서비스 | 유형 | 판정 | 기관별 근거 |", "|---|---|---|---|---|"]
    for r in result["rows"]:
        parts = []
        for p in r["counterparties"]:
            s = f"{p['counterparty']}: {p['verdict']} (원문 {p['policy_docs']}, 이름 언급 {p['docs_naming_subject']}, 주장 {p['claims']}"
            if p["service_scoped"]:
                s += f", 서비스명 일치 {p['service_matched_claims']}"
            if p["verified"]:
                s += f", verified {p['verified']}"
            if p["in_current_version"] is False:
                s += f", **현재 버전에는 없음**(마지막 확인 시행일 {p['last_seen_effective'] or '미상'})"
            if p["reverse_claims"]:
                s += f", 반대 방향 주장 {p['reverse_claims']}"
            parts.append(s + ")")
        lines.append(f"| {r['id']} | {esc(r['service'])} | {r['kind'] or '후보'} | **{r['verdict']}** | {esc('; '.join(parts))} |")
    lines += ["", "## 서비스와 자산", "",
              "같은 자산을 여러 사례 행이 가리키면 별개 시스템이 아니라 같은 시스템의 다른 사업일 수 있다. 자산은 보고서에 적힌 공개 식별자만 넣었다.", ""]
    for a in result.get("shared_assets", []):
        lines.append(f"- 공유 자산 `{a['type']}:{a['asset']}`(개발·운영 {a['developer'] or '미상'}): {', '.join(a['rows'])}")
    lines += [f"- {r['id']}: {', '.join(r['assets'])}" for r in result["rows"] if r.get("assets")]
    lines += ["", "## 근거 예시", ""]
    for r in result["rows"]:
        for p in r["counterparties"]:
            for e in p["examples"]:
                lines.append(f"- {r['id']} {p['counterparty']}: {e['kind']} — {esc(e['task_or_purpose'])} "
                             f"({esc(e['source_url'])}, 수집 {e['collected_at']}, `{e['claim_id']}`)")
    from collections import Counter
    c = Counter(r["verdict"] for r in result["rows"])
    lines += ["", "## 요약", "", ", ".join(f"`{v}` {c.get(v, 0)}" for v in VERDICTS), ""]
    return "\n".join(lines)

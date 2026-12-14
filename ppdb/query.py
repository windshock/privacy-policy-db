"""기업 기준 양방향 조회와 주장 상세."""
import csv
import io
import json

from .names import canonical_name

LOW_QUALITY = ("not_policy", "error_page", "wrong_company")
COLUMNS = ["direction", "from_name", "to_name", "kind", "task_or_purpose", "service", "parent", "status", "grade", "quote",
           "source_url", "collected_at", "effective_at", "doc_quality", "raw_path", "claim_id"]


def _reason_task(row):
    value = row["task"] or row["purpose"]
    if value:
        return value
    return {"placeholder": "(파서 자리표시자)", "missing": "(기재 없음)"}.get(row["task_status"], "(해당 없음)")


def _collected(row):
    if row["collected_at_kind"] == "unknown" or not row["collected_at"]:
        return "(수집일 미상)" if row["capture_id"] else "(원문 없음)"
    prefix = "≤ " if row["collected_at_kind"] == "upper_bound" else ""
    return prefix + row["collected_at"]


def _url(row):
    if row["source_url"]:
        return row["source_url"]
    if not row["capture_id"]:
        return "(원문 없음)"
    return {"header_redirect": "(검색 리디렉트만 기록됨)"}.get(row["url_basis"], "(출처 URL 미기록)")


def latest_captures(conn, as_of):
    """기준일까지 수집된 캡처 중 (조직, 방침 계열)마다 가장 최근 것. 레거시 원문은 파일마다 하나의 출처로 본다."""
    from .changes import family
    best = {}
    for c in conn.execute("SELECT capture_id, org_id, source_url, collected_at, effective_at, method, bundle_path "
                          "FROM capture WHERE status = 'ok' AND collected_at IS NOT NULL AND substr(collected_at, 1, 10) <= ?",
                          (as_of,)):
        src = family(c["source_url"]) if c["method"] != "legacy" else f"legacy:{c['capture_id']}"
        key = (c["org_id"], src)
        rank = (c["effective_at"] or "", c["collected_at"])
        if key not in best or rank > best[key][0]:
            best[key] = (rank, c["capture_id"])
    return {cid for _, cid in best.values()}


def effective_captures(conn, date):
    """(조직, 방침 계열)마다 시행일이 date 이전인 버전 중 가장 최근 것. 시행일을 모르는 캡처는 고르지 않는다."""
    from .changes import family
    best = {}
    for c in conn.execute("SELECT capture_id, org_id, source_url, effective_at, collected_at, method FROM capture "
                          "WHERE status = 'ok' AND effective_at IS NOT NULL AND effective_at <= ?", (date,)):
        src = family(c["source_url"]) if c["method"] != "legacy" else f"legacy:{c['capture_id']}"
        key = (c["org_id"], src)
        if key not in best or (c["effective_at"], c["collected_at"]) > best[key][0]:
            best[key] = ((c["effective_at"], c["collected_at"]), c["capture_id"])
    return {cid for _, cid in best.values()}


EVIDENCE_SELECT = "SELECT r.direction, d.*, e.quote AS ev_quote, e.locator_status"
BEST_EVIDENCE = ("(SELECT e2.evidence_id FROM evidence e2 WHERE e2.claim_id = d.claim_id "
                 "ORDER BY (e2.method LIKE 'manual%') DESC, e2.locator_status = 'exact' DESC LIMIT 1)")


def relations(conn, company, direction="both", kinds=None, statuses=None, as_of=None, include_low_quality=False,
              effective_on=None):
    target = canonical_name(company)
    org = conn.execute("SELECT org_id, canonical_name FROM organization WHERE canonical_name = ?", (target,)).fetchone()
    if not org:
        return {"query": company, "canonical": target, "found": False, "rows": [], "excluded": {}}
    sql = (EVIDENCE_SELECT + " FROM org_relations r JOIN claim_detail d ON d.claim_id = r.claim_id "
           "LEFT JOIN evidence e ON e.evidence_id = " + BEST_EVIDENCE + " WHERE r.org_id = ?")
    params = [org["org_id"]]
    if direction in ("incoming", "outgoing"):
        sql += " AND r.direction = ?"
        params.append(direction)
    if kinds:
        sql += f" AND d.kind IN ({','.join('?' * len(kinds))})"
        params += kinds
    if statuses:
        sql += f" AND d.status IN ({','.join('?' * len(statuses))})"
        params += statuses
    rows, excluded = [], {"low_quality": 0, "not_collected_by_as_of": 0, "superseded_by_as_of": 0}
    latest = latest_captures(conn, as_of) if as_of else None
    in_force = effective_captures(conn, effective_on) if effective_on else None
    excluded["not_in_force"] = 0
    found = list(conn.execute(sql, params))
    if direction in ("both", "via"):
        # 재위탁 경유: 다른 기업 방침에서 이 조직이 상위 수탁자(parent)로 기재된 재위탁 주장
        via_sql = (EVIDENCE_SELECT.replace("r.direction", "'via' AS direction") +
                   " FROM claim_detail d LEFT JOIN evidence e ON e.evidence_id = " + BEST_EVIDENCE +
                   " WHERE d.kind = 'sub_outsourcing' AND json_extract(d.origin_detail, '$.parent') IS NOT NULL")
        found += [r for r in conn.execute(via_sql)
                  if canonical_name(json.loads(r["origin_detail"]).get("parent")) == org["canonical_name"]
                  and (not statuses or r["status"] in statuses)]
    for row in found:
        if direction == "via" and row["direction"] != "via":
            continue
        if not include_low_quality and row["doc_quality"] in LOW_QUALITY:
            excluded["low_quality"] += 1
            continue
        if as_of:
            # 상한만 아는 수집일은 그 상한이 기준일 이전일 때만 "기준일에 이미 수집됨"으로 본다.
            if not row["collected_at"] or row["collected_at"][:10] > as_of:
                excluded["not_collected_by_as_of"] += 1
                continue
            if row["capture_id"] and row["capture_id"] not in latest:
                excluded["superseded_by_as_of"] += 1  # 같은 출처의 더 최근 캡처가 기준일 이전에 있다
                continue
        if effective_on and row["capture_id"] not in in_force:
            excluded["not_in_force"] += 1  # 그날 시행 중이던 버전이 아니거나 시행일을 모른다
            continue
        quote = row["ev_quote"] if row["locator_status"] in ("exact", "ambiguous") else None
        detail = json.loads(row["origin_detail"]) if row["origin_detail"] and row["origin_detail"].startswith("{") else {}
        rows.append({
            "direction": row["direction"], "from_name": row["from_name"], "to_name": row["to_name"],
            "to_name_raw": row["to_name_raw"], "kind": row["kind"], "task_or_purpose": _reason_task(row),
            "service": detail.get("service"), "parent": detail.get("parent"),
            "status": row["status"], "grade": row["grade"],
            "quote": quote or {"not_found": "(원문에서 이름을 찾지 못함)", "no_raw": "(원문 없음)"}.get(
                row["locator_status"], "(근거 없음)"),
            "locator_status": row["locator_status"], "source_url": _url(row), "collected_at": _collected(row),
            "effective_at": row["effective_at"] or "(시행일 미추출)", "doc_quality": row["doc_quality"],
            "raw_path": row["raw_path"] or "(원문 없음)", "origin": row["origin"], "claim_id": row["claim_id"],
        })
    order = {"incoming": 0, "outgoing": 1, "via": 2}
    rows.sort(key=lambda r: (order[r["direction"]], r["kind"], r["from_name"], r["to_name"], r["claim_id"]))
    return {"query": company, "canonical": org["canonical_name"], "org_id": org["org_id"], "found": True,
            "scope": "public_source_claims", "as_of": as_of, "effective_on": effective_on, "rows": rows, "excluded": excluded}


def render(result, fmt):
    if fmt == "json":
        return json.dumps(result, ensure_ascii=False, indent=2)
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])
        return buf.getvalue()
    if not result["found"]:
        return f"# {result['query']}\n\nDB에 `{result['canonical']}` 조직이 없다.\n"
    esc = lambda v: str(v).replace("|", "/").replace("\n", " ")
    out = [f"# {result['canonical']} 공개 방침 관계 주장", "",
           "자동 이관된 주장은 `candidate`다. `verified`만 원문 대조를 거쳤다. 제3자 제공은 위탁과 별도 유형이다.", ""]
    ex = result["excluded"]
    if any(ex.values()):
        out += [f"제외: 품질 미달 원문 {ex['low_quality']}건(`--include-low-quality`로 표시), "
                f"기준일 이전 수집 확인 불가 {ex['not_collected_by_as_of']}건, "
                f"기준일 이전의 더 최근 버전으로 대체 {ex.get('superseded_by_as_of', 0)}건, "
                f"지정일에 시행 중이 아니거나 시행일 미상 {ex.get('not_in_force', 0)}건.", ""]
    for direction, title in (("incoming", "유입 — 다른 기업 방침에 기재됨"), ("outgoing", "유출 — 자기 방침에 기재한 상대"),
                             ("via", "경유 — 다른 기업 방침에서 이 조직이 다시 맡긴 곳(재위탁)")):
        rows = [r for r in result["rows"] if r["direction"] == direction]
        if direction == "via" and not rows:
            continue
        out += [f"## {title} ({len(rows)})", "",
                "| 원천 | 대상 | 유형 | 서비스 | 상위 수탁자 | 업무·목적 | 상태 | 근거 등급 | 인용 | URL | 수집일 | 원문 품질 | claim |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        out += [f"| {esc(r['from_name'])} | {esc(r['to_name'])} | {r['kind']} | {esc(r['service'] or '')[:30]} | "
                f"{esc(r['parent'] or '')} | {esc(r['task_or_purpose'])[:80]} | "
                f"{r['status']} | {r['grade']} | {esc(r['quote'])[:120]} | {esc(r['source_url'])} | "
                f"{esc(r['collected_at'])} | {r['doc_quality']} | `{r['claim_id']}` |" for r in rows]
        out.append("")
    return "\n".join(out)


def show_claim(conn, claim_id, root, context=2):
    claim = conn.execute("SELECT * FROM claim_detail WHERE claim_id = ?", (claim_id,)).fetchone()
    if not claim:
        return None
    evidence = [dict(r) for r in conn.execute("SELECT * FROM evidence WHERE claim_id = ? ORDER BY evidence_id", (claim_id,))]
    reviews = [dict(r) for r in conn.execute("SELECT * FROM review WHERE claim_id = ? ORDER BY review_id", (claim_id,))]
    text = (root / claim["raw_path"]).read_text(encoding="utf-8") if claim["raw_path"] else None
    for ev in evidence:
        if text is not None and ev["char_start"] is not None:
            lines = text.split("\n")
            line_no = text.count("\n", 0, ev["char_start"])
            ev["line"] = line_no + 1
            ev["context"] = "\n".join(lines[max(0, line_no - context): line_no + context + 1])
    return {"claim": dict(claim), "evidence": evidence, "reviews": reviews}

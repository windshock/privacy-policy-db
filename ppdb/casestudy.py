"""수동 조사 사례(case-studies/<name>/case_claims.json)를 service·manual_research 주장으로 적재하고 사례 판정을 만든다.

판정은 DB 상태에서 계산하는 파생물이다. 공개 근거만으로 보안관리 누락을 확정하지 않는다.
"""
import json
import re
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


def names_in(text, names):
    """'SK 플래닛㈜'처럼 띄어 쓴 표기도 찾도록 공백을 지우고 비교한다."""
    squeezed = re.sub(r"\s+", "", text)
    return any(re.sub(r"\s+", "", n) in squeezed for n in names)


def _policy_mentions(conn, org_id, subject_names, root):
    """조직의 수집된 방침 원문(품질 미달 제외)에 대상 이름이 나오는지. (원문 수, 언급 원문 수)"""
    docs = conn.execute("SELECT DISTINCT d.raw_path FROM capture c JOIN document d ON d.sha256 = c.sha256 "
                        "WHERE c.org_id = ? AND c.status = 'ok' AND d.doc_quality NOT IN "
                        "('not_policy', 'error_page', 'wrong_company')", (org_id,)).fetchall()
    hits = sum(1 for d in docs if names_in((root / d["raw_path"]).read_text(encoding="utf-8"), subject_names))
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


PROCESSING_KINDS = ("outsourcing", "operation", "sub_outsourcing", "third_party_provision")


def timeline(conn, name: str, root: Path = ROOT):
    """처리 관계 사례 행마다 상대 기관 방침의 버전별 SK플래닛 기재 여부를 시행일 순으로 모은다.

    버전 = 방침 품질 문서의 sha256. 같은 내용을 여러 번 수집했으면 한 버전으로 묶는다.
    서비스별 수탁자 표를 쓰는 방침은 사례 서비스명이 맞는 주장만 센다(verdicts와 같은 규칙).
    """
    from .versions import attachment_parents
    case = json.loads(case_path(name, root).read_text(encoding="utf-8"))
    subject = f"org:{canonical_name(case['subject'])}"
    subject_names = name_variants(case["subject"])
    parents = attachment_parents(root / "data/discovery/version_links.jsonl")
    children = {}
    for url, caps in parents.items():
        if not url.lower().split("?")[0].endswith(".pdf") and len(caps) > 1:
            # 계속 바뀌는 HTML 현황 페이지는 오늘 내용이므로, 링크한 버전 중 가장 최신 버전에만 붙인다.
            dated = conn.execute("SELECT capture_id, COALESCE(effective_at, substr(collected_at, 1, 10)) AS d FROM capture "
                                 "WHERE capture_id IN (%s)" % ",".join("?" * len(caps)), sorted(caps)).fetchall()
            if dated:
                top = max(r["d"] or "" for r in dated)
                caps = {r["capture_id"] for r in dated if (r["d"] or "") == top}
        for cap in caps:
            children.setdefault(cap, set()).add(url)
    out = []
    for row in case["rows"]:
        if row["kind"] not in PROCESSING_KINDS:
            continue
        keys = [k.split(" (")[0].strip() for k in row["service"].split(" / ")]
        per_cp = []
        for cp in row["counterparties"]:
            org = f"org:{canonical_name(cp)}"
            forward = (subject, org) if row["direction"] == "skp_to_counterparty" else (org, subject)
            caps = conn.execute(
                "SELECT c.capture_id, c.method, c.effective_at, c.collected_at, c.source_url, c.sha256, d.raw_path "
                "FROM capture c JOIN document d ON d.sha256 = c.sha256 WHERE c.org_id = ? AND c.status = 'ok' "
                "AND d.doc_quality = 'policy' ORDER BY c.collected_at", (org,)).fetchall()
            versions = {}
            for c in caps:
                if c["source_url"] in parents:
                    continue  # 첨부는 부모 버전 행에 합친다
                v = versions.setdefault(c["sha256"], {"sha256": c["sha256"], "effective_at": c["effective_at"],
                                                      "collected_at": c["collected_at"], "methods": set(), "urls": set(),
                                                      "capture_ids": [], "raw_path": c["raw_path"]})
                v["methods"].add(c["method"])
                v["urls"].add(c["source_url"])
                v["capture_ids"].append(c["capture_id"])
                v["effective_at"] = v["effective_at"] or c["effective_at"]
            rows_out = []
            for v in versions.values():
                path = root / v["raw_path"]
                text = path.read_text(encoding="utf-8") if path.exists() else ""
                attach_urls = sorted({u for cid in v["capture_ids"] for u in children.get(cid, ())})
                attach_caps = []
                for u in attach_urls:  # 첨부 URL마다 가장 최근 성공 캡처
                    a = conn.execute("SELECT c.capture_id, d.raw_path FROM capture c JOIN document d ON d.sha256 = c.sha256 "
                                     "WHERE c.org_id = ? AND c.source_url = ? AND c.status = 'ok' "
                                     "ORDER BY c.collected_at DESC LIMIT 1", (org, u)).fetchone()
                    if a:
                        attach_caps.append(a["capture_id"])
                        apath = root / a["raw_path"]
                        text += "\n" + (apath.read_text(encoding="utf-8") if apath.exists() else "")
                v["capture_ids"] = v["capture_ids"] + attach_caps
                # 첨부 파일 경로에 날짜가 있으면(예: /download/20191017/) 목록의 날짜로 쓴다. SKT의 옛 버전 페이지는
                # 시행일보다 늦은 날짜의 첨부를 연결하므로, 목록이 실제로 공개된 날은 첨부 날짜다.
                attach_dates = sorted(f"{m.group(1)}-{m.group(2)}-{m.group(3)}" for u in attach_urls
                                      for m in [re.search(r"/(20\d{2})(\d{2})(\d{2})/", u)] if m)
                v["list_date"] = attach_dates[-1] if attach_dates and attach_caps else None
                claims = conn.execute(
                    "SELECT claim_id, kind, task, purpose, origin_detail FROM claim WHERE capture_id IN (%s) "
                    "AND from_org_id = ? AND to_org_id = ?" % ",".join("?" * len(v["capture_ids"])),
                    (*v["capture_ids"], *forward)).fetchall()
                svc = lambda c: (json.loads(c["origin_detail"]).get("service") if (c["origin_detail"] or "").startswith("{") else None)
                scoped = any(svc(c) for c in claims)
                matched = [c for c in claims if not scoped or any(k and k in (svc(c) or "") for k in keys)]
                seen, carried = {}, set()
                for c in matched:
                    key = (c["kind"], (c["task"] or c["purpose"] or "")[:100])
                    seen.setdefault(key, c["claim_id"])
                    if scoped and (c["origin_detail"] or "").startswith("{") and json.loads(c["origin_detail"]).get("service_carried"):
                        carried.add(seen[key])
                kind = "third_party_provision" if row["kind"] == "third_party_provision" else "outsourcing"
                listed = conn.execute(
                    "SELECT COUNT(*) FROM claim WHERE capture_id IN (%s) AND kind = ?" % ",".join("?" * len(v["capture_ids"])),
                    (*v["capture_ids"], kind)).fetchone()[0]
                # 원문 근접 확인: 서비스명 줄부터 8줄 안에 대상 이름이 있는지(PDF 표 추출 누락을 사람이 확인하도록 돕는 보조 근거).
                text_lines = text.split("\n")
                block_hit = any(names_in("\n".join(text_lines[i:i + 9]), subject_names)
                                for i, line in enumerate(text_lines) if any(k and k in line for k in keys))
                rows_out.append({
                    "list_date": v["list_date"], "text_block_hit": block_hit,
                    "relation_list_found": bool(listed), "attachments": attach_urls,
                    "attachments_captured": len(attach_caps),
                    "effective_at": v["effective_at"], "first_collected_at": v["collected_at"],
                    "methods": sorted(v["methods"]), "urls": sorted(v["urls"]), "sha256": v["sha256"],
                    "names_subject": names_in(text, subject_names), "claims": len(claims),
                    "service_scoped": scoped, "matched": [{"kind": k, "task": t, "claim_id": i, "service_carried": i in carried}
                                for (k, t), i in seen.items()]})
            rows_out.sort(key=lambda r: (r["effective_at"] or r["first_collected_at"][:10], r["first_collected_at"]))
            when = lambda r: r["list_date"] or r["effective_at"] or r["first_collected_at"][:10]
            hits = [r for r in rows_out if r["matched"]]
            text_only = [when(r) for r in rows_out if not r["matched"] and r["text_block_hit"]]
            dated = [r for r in rows_out if r["effective_at"]]
            latest = rows_out[-1] if rows_out else None
            per_cp.append({
                "counterparty": cp, "versions": rows_out,
                "first_seen": when(hits[0]) if hits else None,
                "last_seen": when(hits[-1]) if hits else None,
                "earliest_version": dated[0]["effective_at"] if dated else None,
                "list_missing_before_first_seen": [r["effective_at"] or r["first_collected_at"][:10] for r in rows_out
                                                   if hits and not r["relation_list_found"] and rows_out.index(r) < rows_out.index(hits[0])],
                "absent_just_before": next((when(r)
                                            for r in reversed(rows_out[:rows_out.index(hits[0])] if hits else [])
                                            if r["relation_list_found"]), None),
                "absent_with_list": [when(r) for r in rows_out
                                     if r["relation_list_found"] and not r["matched"] and not r["text_block_hit"]],
                "in_latest_version": bool(latest and latest["matched"]),
                "dated_versions": len(dated),
                "text_only": text_only,
                "text_first_seen": next((when(r) for r in rows_out if r["matched"] or r["text_block_hit"]), None),
                "gaps": [r["effective_at"] for r in rows_out if hits and r["effective_at"] and not r["matched"]
                         and r["relation_list_found"] and not r["text_block_hit"]
                         and hits[0]["effective_at"] and hits[-1]["effective_at"]
                         and hits[0]["effective_at"] < r["effective_at"] < hits[-1]["effective_at"]],
                "named_without_claim": [r["effective_at"] or r["first_collected_at"][:10] for r in rows_out
                                        if r["names_subject"] and not r["claims"]],
            })
        out.append({"id": row["id"], "service": row["service"], "kind": row["kind"], "relation": row["relation"],
                    "direction": row["direction"], "counterparties": per_cp})
    return {"subject": case["subject"], "rows": out}


def internal_checks(verdict_rows, timeline_rows):
    """공개 방침으로 확인할 수 없는 항목을 사례 행마다 정리한다. 판정을 바꾸지 않는다."""
    tl = {r["id"]: r for r in timeline_rows}
    out = []
    for r in verdict_rows:
        items = []
        processing = r["kind"] in PROCESSING_KINDS
        cps = {p["counterparty"]: p for p in r["counterparties"]}
        if r["verdict"] == "db_confirmed":
            items.append("현재 유효한 위탁·운영 계약서와 계약 기간")
            items.append("SK플래닛이 맡은 시스템·데이터 범위와 개인정보 처리 항목, 보관 위치")
            items.append("내부 자산대장·개인정보 처리 시스템 목록 등록 여부")
            items.append("위탁자의 수탁자 교육·점검 기록, 재위탁 여부")
            for p in r["counterparties"]:
                if p["verdict"] == "db_confirmed" and p.get("in_current_version") is False:
                    items.append(f"{p['counterparty']}: 현재 방침에서 빠짐(마지막 기재 {p.get('last_seen_effective') or '미상'}). "
                                 "관계 종료 시점과 보유 개인정보의 반환·파기 기록")
            for p in (tl.get(r["id"]) or {}).get("counterparties", []):
                if p.get("absent_just_before"):
                    items.append(f"{p['counterparty']}: 공개 원문상 {p['first_seen']} 버전에서 처음 기재됐다. 직전 목록 버전"
                                 f"({p['absent_just_before']})에는 없었다. 계약 시작일과 대조")
                elif p.get("list_missing_before_first_seen"):
                    items.append(f"{p['counterparty']}: 공개 원문상 첫 기재는 {p['first_seen']}이지만, 그 이전 버전은 위탁 목록이 본문에 없다. "
                                 "실제 시작 시점은 계약서로 확인")
                elif p["first_seen"] and p["earliest_version"] and p["first_seen"] == p["earliest_version"]:
                    items.append(f"{p['counterparty']}: 수집한 가장 이른 버전({p['earliest_version']})부터 기재됨. 실제 시작 시점은 계약서로 확인")
                elif p["first_seen"] and not p["earliest_version"]:
                    items.append(f"{p['counterparty']}: 시행일이 표시된 과거 버전이 없어 시작 시점을 공개 자료로 알 수 없음")
        elif r["verdict"] == "business_only":
            items.append("구축 이후 운영·유지보수 계약이 남아 있는지")
            items.append("SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지")
        elif r["verdict"] == "needs_internal_check":
            items.append("처리 관계로 조사됐으나 상대 방침에 SK플래닛 기재가 없음. 계약 유무와 개인정보 접근 여부")
        elif r["verdict"] == "collection_gap":
            missing = [p["counterparty"] for p in r["counterparties"] if p["verdict"] == "collection_gap"]
            items.append(f"상대 방침 미확보({', '.join(missing)}). 방침 URL 또는 계약 관계를 내부 자료로 확인")
        if processing and r["verdict"] != "db_confirmed":
            items.append("처리 관계(위탁·운영)로 조사된 행이다. 공개 근거가 없으므로 내부 확인 전에는 판단을 보류한다")
        for name, p in cps.items():
            if p["verdict"] == "needs_internal_check" and r["verdict"] == "db_confirmed":
                items.append(f"{name}: 방침에 SK플래닛 기재 없음. 이 기관과의 직접 계약이 있는지")
        out.append({"id": r["id"], "service": r["service"], "verdict": r["verdict"], "items": items})
    return out


def render_timeline(tl, checks, date: str) -> str:
    esc = lambda v: str(v or "").replace("|", "/").replace("\n", " ")
    lines = [f"# {tl['subject']} 처리 관계 사례의 원문·시점 검증과 내부 확인 항목 ({date})", "",
             "생성: `python3 -m ppdb case-timeline skplanet`. 위탁·운영처럼 개인정보 처리가 걸린 사례 행마다, "
             "상대 기관이 공개한 방침의 모든 수집 버전에서 SK플래닛 기재를 시행일 순으로 확인했다.", "",
             "- 버전은 방침 문서의 내용 해시 하나다. 같은 내용을 여러 번 수집했으면 한 줄로 묶었다.",
             "- 시행일이 없는 버전은 최초 수집일로 정렬했다.",
             "- 서비스별로 수탁자를 적는 방침은 사례 서비스명이 맞는 주장만 셌다.",
             "- '서비스명 윗행 승계'는 PDF 표에서 서비스 칸이 비어 윗행 서비스명을 물려받은 주장이다. 원문 PDF로 한 번 더 확인한다.",
             "- '목록 날짜'는 첨부 파일 경로의 날짜다. 옛 SK텔레콤 버전 페이지는 시행일보다 늦은 날짜의 첨부를 연결하므로, 첫·마지막 기재는 이 날짜로 셌다.",
             "- '원문 근접'은 서비스명이 나온 줄부터 8줄 안에 SK플래닛 이름이 있는지다. 주장이 없을 때 쓰는 보조 근거라 원문으로 확인한다.",
             "- '관계 목록'은 그 버전(첨부 포함)에서 위탁·제공 주장이 하나라도 나왔는지다. 없으면 목록이 팝업·별도 페이지에 있어 판단할 수 없다.",
             "- 방침 기재는 그 시점에 공개된 사실일 뿐이다. 계약·운영 책임은 내부 확인 항목으로 남겼다.", "",
             "## 요약", "",
             "| ID | 서비스 | 상대 기관 | 시행일 있는 버전 | 첫 기재 | 마지막 기재 | 최신 버전 기재 |",
             "|---|---|---|---|---|---|---|"]
    for r in tl["rows"]:
        for p in r["counterparties"]:
            lines.append(f"| {r['id']} | {esc(r['service'])} | {p['counterparty']} | {p['dated_versions']}/{len(p['versions'])} | "
                         f"{p['first_seen'] or '-'} | {p['last_seen'] or '-'} | {'예' if p['in_latest_version'] else '**아니오**'} |")
    lines += ["", "## 버전별 기록", ""]
    for r in tl["rows"]:
        lines += [f"### {r['id']} {r['service']} ({r['kind']}: {r['relation']})", ""]
        for p in r["counterparties"]:
            lines += [f"**{p['counterparty']}**", ""]
            if not p["versions"]:
                lines += ["- 수집된 방침 버전 없음", ""]
                continue
            lines += ["| 시행일 | 목록 날짜 | 최초 수집 | 수집 방법 | 관계 목록 | SK플래닛 이름 | 원문 근접 | 맞는 주장 | URL |",
                      "|---|---|---|---|---|---|---|---|---|"]
            for v in p["versions"]:
                tasks = "; ".join(f"{m['kind']}: {m['task']} (`{m['claim_id']}`" + (", 서비스명 윗행 승계" if m.get("service_carried") else "")
                                  + ")" for m in v["matched"]) or "-"
                lines.append(f"| {v['effective_at'] or '미상'} | {v['list_date'] or '-'} | {v['first_collected_at'][:10]} | {', '.join(v['methods'])} | "
                             f"{'있음' if v['relation_list_found'] else '**없음**'}"
                             f"{' (첨부 ' + str(v['attachments_captured']) + '/' + str(len(v['attachments'])) + ')' if v['attachments'] else ''} | "
                             f"{'있음' if v['names_subject'] else '없음'} | {'있음' if v['text_block_hit'] else '-'} | "
                             f"{esc(tasks)} | {esc(v['urls'][0])} |")
            notes = []
            if p["gaps"]:
                notes.append(f"첫 기재와 마지막 기재 사이에 기재가 없는 버전: {', '.join(p['gaps'])}")
            if p["named_without_claim"]:
                notes.append(f"이름은 있으나 주장이 없는 버전(추출 누락 후보): {', '.join(p['named_without_claim'])}")
            if p["text_only"]:
                notes.append(f"주장은 없지만 원문에서 서비스명 근처에 SK플래닛이 있는 버전(PDF 표 추출 누락 후보, 원문 확인 필요): "
                             f"{', '.join(p['text_only'][:12])}" + (" 외" if len(p["text_only"]) > 12 else ""))
            if p["absent_just_before"]:
                notes.append(f"{p['first_seen']} 버전에서 처음 기재됐다. 직전 목록 버전({p['absent_just_before']})에는 없었다")
            if p["list_missing_before_first_seen"]:
                lost = p["list_missing_before_first_seen"]
                notes.append(f"첫 기재 이전 버전 {len(lost)}개({lost[0]}~{lost[-1]})는 본문에 위탁·제공 목록이 없다(팝업·첨부로 추정). "
                             "이 기간의 관계 유무는 공개 원문으로 판단할 수 없다")
            if p["absent_with_list"] and p["first_seen"]:
                notes.append(f"목록은 있으나 SK플래닛이 없는 버전: {', '.join(p['absent_with_list'][:12])}"
                             + (" 외" if len(p["absent_with_list"]) > 12 else ""))
            if p["first_seen"] and p["first_seen"] == p["earliest_version"] and not p["absent_just_before"]:
                notes.append("수집한 가장 이른 버전부터 기재돼 있다. 실제 시작은 더 이를 수 있다")
            lines += [""] + [f"- {n}" for n in notes] + ([""] if notes else [])
    lines += ["## 내부 확인 항목", "",
              "공개 방침으로 확인할 수 없는 항목이다. 사례 판정은 바꾸지 않았다. 내부 자료(계약서, 자산대장, 개인정보 처리 시스템 목록)로 확인한다.", ""]
    for c in checks:
        lines.append(f"- **{c['id']} {esc(c['service'])}** (`{c['verdict']}`)")
        lines += [f"  - {i}" for i in c["items"]]
    return "\n".join(lines) + "\n"

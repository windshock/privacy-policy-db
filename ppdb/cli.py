import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from . import appstore, audit, egolite, casestudy, changes, check, collect, db, discover, exporter, extract, legacy, pilot, query, reviews, stats, versions, wayback
from .util import DEFAULT_DB, DISCOVERY, LEGACY_JSON, POLICIES_DIR, PROVENANCE, QUALITY_OVERRIDES, REVIEWS, ROOT, SEEDS, VERSION_LINKS


def cmd_init(args):
    conn = db.connect(args.db)
    print(f"{args.db}: schema version {db.migrate(conn)}")


def cmd_audit(args):
    origin = Path(args.origin_repo) if args.origin_repo else None
    result = audit.run_audit(ROOT, origin_repo=origin, provenance_out=PROVENANCE)
    stem = ROOT / "reports" / f"baseline-{args.date.replace('-', '')}"
    stem.parent.mkdir(parents=True, exist_ok=True)
    stem.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    stem.with_suffix(".md").write_text(audit.render_markdown(result, args.date), encoding="utf-8")
    c = result["counts"]
    print(f"records {c['records']}, txt {c['txt_files']}, quality {c['doc_quality']} -> {stem}.{{md,json}}")


def cmd_import_legacy(args):
    conn = db.connect(args.db)
    db.migrate(conn)
    run_id, counts = legacy.import_legacy(conn, Path(args.json), POLICIES_DIR, PROVENANCE, ROOT, QUALITY_OVERRIDES)
    print(run_id, json.dumps(counts, ensure_ascii=False, sort_keys=True))


def cmd_import_reviews(args):
    conn = db.connect(args.db)
    print(f"replayed {reviews.replay(conn, REVIEWS, ROOT)} reviews")


def cmd_check(args):
    failures = check.run_checks(db.connect(args.db), ROOT)
    for f in failures:
        print("FAIL", f)
    print("check ok" if not failures else f"{len(failures)} check(s) failed")
    return 1 if failures else 0


def cmd_build(args):
    target = Path(args.db)
    tmp = target.with_suffix(".building")
    if tmp.exists():
        tmp.unlink()
    conn = db.connect(tmp)
    db.migrate(conn)
    run_id, counts = legacy.import_legacy(conn, Path(args.json), POLICIES_DIR, PROVENANCE, ROOT, QUALITY_OVERRIDES)
    sources = discover.load(conn, DISCOVERY)
    sources += discover.load_seeds(conn, SEEDS)
    sources += versions.load(conn, VERSION_LINKS)
    sources += appstore.load(conn, ROOT / "data/discovery/appstore.jsonl")
    sources += discover.load_service_search(conn, ROOT / "data/discovery/service_search.jsonl")
    bundles = collect.load_bundles(conn, collect.CAPTURES, ROOT)
    versions.apply_label_dates(conn, VERSION_LINKS)
    extracted = extract.run(conn, ROOT)
    case_claims = casestudy.load(conn, "skplanet", ROOT)
    change_count = changes.run(conn)
    replayed = reviews.replay(conn, REVIEWS, ROOT)
    failures = check.run_checks(conn, ROOT)
    conn.close()
    for f in failures:
        print("FAIL", f)
    if failures:
        print(f"build failed; partial DB left at {tmp}")
        return 1
    os.replace(tmp, target)
    claims = sum(v for k, v in counts.items() if k.startswith("claims_"))
    print(f"{target}: {run_id}, {claims} claims, {replayed} reviews replayed, {sources} policy sources, {bundles} captures, {sum(v for k, v in extracted.items() if k.startswith('claims_'))} extracted claims, {case_claims} case claims, {change_count} change candidates, check ok")
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True))
    return 0


def cmd_query(args):
    result = query.relations(db.connect(args.db), args.company, args.direction, args.kind, args.status,
                             args.as_of, args.include_low_quality, args.effective_on)
    print(query.render(result, args.format), end="" if args.format == "csv" else "\n")
    return 0 if result["found"] else 1


def cmd_show(args):
    result = query.show_claim(db.connect(args.db), args.claim_id, ROOT, args.context)
    if not result:
        print(f"claim not found: {args.claim_id}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_review(args):
    try:
        ev = reviews.record_review(db.connect(args.db), REVIEWS, args.claim_id, args.decision, args.reviewer,
                                   args.quote, args.evidence, args.note, ROOT)
    except reviews.ReviewError as exc:
        print(f"review rejected: {exc}", file=sys.stderr)
        return 1
    print(f"recorded {args.decision} for {args.claim_id}" + (f" (evidence {ev})" if ev else ""))


def cmd_discover(args):
    conn = db.connect(args.db)
    items, rows = discover.run(conn, DISCOVERY, args.limit, args.company, args.workers, not args.offline, ROOT,
                               render=args.render, missing_only=args.missing_only, unchecked=args.unchecked)
    stats = discover.summarize(items, rows)
    n = discover.load(conn, DISCOVERY)
    print(json.dumps(stats, ensure_ascii=False), f"-> {DISCOVERY} ({len(rows)} rows; {n} sources in DB)")


def cmd_collect(args):
    conn = db.connect(args.db)
    db.migrate(conn)
    discover.load_seeds(conn, SEEDS)
    if args.url:
        if not args.company or len(args.company) != 1:
            print("--url에는 --company 하나가 필요하다", file=sys.stderr)
            return 2
        from .names import canonical_name
        targets = [(f"org:{canonical_name(args.company[0])}", u, None, "manual") for u in args.url]
    else:
        statuses = args.status or ["active", "candidate"]
        sql = (f"SELECT org_id, url, source_id, discovered_via FROM policy_source p "
               f"WHERE status IN ({','.join('?' * len(statuses))})")
        params = list(statuses)
        if args.skip_collected:
            sql += " AND NOT EXISTS (SELECT 1 FROM capture c WHERE c.method = 'playwright' AND c.source_url = p.url)"
        if args.retry_failed:  # 실패만 있고 성공한 적 없는 URL만 다시 시도한다
            sql += (" AND EXISTS (SELECT 1 FROM capture c WHERE c.source_url = p.url AND c.status = 'failed')"
                    " AND NOT EXISTS (SELECT 1 FROM capture c WHERE c.source_url = p.url AND c.status = 'ok')")
        if args.via:
            sql += f" AND discovered_via IN ({','.join('?' * len(args.via))})"
            params += args.via
        if args.company:
            from .names import canonical_name
            orgs = [f"org:{canonical_name(c)}" for c in args.company]
            sql += f" AND org_id IN ({','.join('?' * len(orgs))})"
            params += orgs
        rows = conn.execute(sql + " ORDER BY org_id, discovered_via, url", params).fetchall()
        seen, targets = set(), []
        for r in rows:
            if not r["url"].startswith(("http://", "https://")) or "javascript" in r["url"]:
                continue  # mailto:, javascript: 같은 링크는 방침 페이지가 아니다
            if r["url"] not in seen:
                seen.add(r["url"])
                via = r["discovered_via"]
                targets.append((r["org_id"], r["url"], r["source_id"], "manual" if via == "manual" else
                                "header" if via == "legacy_header" else "discovered"))
        if args.limit:
            targets = targets[:args.limit]
    print(f"collecting {len(targets)} URL(s)", flush=True)
    with collect.Collector(screenshot=not args.no_screenshot) as collector:
        for n, (org_id, url, source_id, basis) in enumerate(targets, 1):
            print(f"-> [{n}/{len(targets)}] {url}", flush=True)
            meta = collector.capture(org_id, url, source_id, basis)
            print(f"{meta['status']:6} {meta.get('doc_quality', '-'):12} tables={meta.get('tables', 0):<3} "
                  f"{org_id} {url} {meta.get('failure_reason') or ''}", flush=True)
    n = collect.load_bundles(conn, collect.CAPTURES, ROOT)
    print(f"{n} capture bundle(s) in DB")


def cmd_case_report(args):
    conn = db.connect(args.db)
    result = casestudy.verdicts(conn, args.case, ROOT)
    stem = ROOT / "reports" / f"{args.case}-case-verdicts-{args.date.replace('-', '')}"
    stem.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    stem.with_suffix(".md").write_text(casestudy.render(result, args.date), encoding="utf-8")
    from collections import Counter
    print(dict(Counter(r["verdict"] for r in result["rows"])), f"-> {stem}.{{md,json}}")


def cmd_case_timeline(args):
    conn = db.connect(args.db)
    tl = casestudy.timeline(conn, args.case, ROOT)
    checks = casestudy.internal_checks(casestudy.verdicts(conn, args.case, ROOT)["rows"], tl["rows"])
    stem = ROOT / "reports" / f"{args.case}-case-timeline-{args.date.replace('-', '')}"
    stem.with_suffix(".json").write_text(json.dumps({**tl, "internal_checks": checks}, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8")
    stem.with_suffix(".md").write_text(casestudy.render_timeline(tl, checks, args.date), encoding="utf-8")
    print(len(tl["rows"]), "processing rows,", sum(len(c["items"]) for c in checks), "internal check items", f"-> {stem}.{{md,json}}")


def cmd_pilot(args):
    conn = db.connect(args.db)
    path = ROOT / "data/discovery" / f"pilot-{args.name}.json"
    if args.action == "select":
        chosen = pilot.select(conn, ROOT)
        path.write_text(json.dumps({"name": args.name, "selected": chosen}, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8")
        from collections import Counter
        print(len(chosen), dict(Counter(c["reason"].split(":")[0] for c in chosen)), f"-> {path}")
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    if args.action == "collect":
        with collect.Collector(screenshot=not args.no_screenshot) as collector:
            for item in data["selected"]:
                meta = collector.capture(item["org_id"], item["url"], None, "discovered")
                print(f"{meta['status']:6} {meta.get('doc_quality', '-'):12} tables={meta.get('tables', 0):<3} "
                      f"{item['org_id']} {item['url']} {meta.get('failure_reason') or ''}", flush=True)
        print(f"{collect.load_bundles(conn, collect.CAPTURES, ROOT)} capture bundle(s) in DB; run build to extract")
        return 0
    result = pilot.report(conn, data, ROOT)
    stem = ROOT / "reports" / f"pilot-{args.name}"
    stem.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    stem.with_suffix(".md").write_text(pilot.render(result, args.name), encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False), f"-> {stem}.{{md,json}}")


def cmd_diff(args):
    from .names import canonical_name
    conn = db.connect(args.db)
    org = f"org:{canonical_name(args.company)}"
    groups = changes.versions(conn, org)
    for fam, caps in groups.items():
        print(f"## {fam}: " + " → ".join(f"{c['effective_at'] or '(시행일 미상)'}" for c in caps))
    rows = changes.report(conn, org)
    if not rows:
        print("변경 후보 없음 (버전이 하나뿐이거나 추출 주장이 같다)")
    for r in rows:
        print(f"{r['change_type']:8} {r['kind']:22} {r['to_name']:<20} "
              f"{r['prev_eff'] or r['prev_col'][:10]} → {r['next_eff'] or r['next_col'][:10]}  {r['source_url']}")


def cmd_retable(args):
    n = collect.retable(collect.CAPTURES, args.reason, set(args.capture) if args.capture else None)
    print(f"tables.json regenerated in {n} bundle(s); run build to re-extract")


def cmd_stats(args):
    result = stats.collect_stats(db.connect(args.db))
    path = ROOT / "reports" / f"db-status-{args.date.replace('-', '')}.md"
    path.write_text(stats.render(result, args.date), encoding="utf-8")
    print(path.read_text(encoding="utf-8"))


def cmd_export_legacy(args):
    records, meta = exporter.export_legacy(db.connect(args.db), args.as_of)
    out = ROOT / "docs/flow-map/db_export_policies.json"
    out.write_text(json.dumps(records, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    out.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False), f"-> {out}")
    print("그래프 재생성: PPDB_POLICIES_JSON=docs/flow-map/db_export_policies.json PPDB_OUT_SUFFIX=_db "
          "node scripts/analyze_depth_weighted_risk.js && (같은 환경변수로) node scripts/build_sector_map_html.js")


def cmd_assets(args):
    from . import assets
    conn = db.connect(args.db)
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    res = assets.run(conn, ROOT, args.subject, out, args.date, play=not args.no_play)
    hosts = res["hosts"]
    print(len(res["services"]), "services,", len(hosts), "hosts,", sum(bool(h["dns"]["ips"]) for h in hosts.values()), "resolving,",
          sum(h["owner_is_subject"] for h in hosts.values()), "owned by subject", f"-> {out}/assets.md")


def cmd_assets_guess(args):
    from . import assets
    conn = db.connect(args.db)
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    out.mkdir(parents=True, exist_ok=True)
    res = assets.guess(conn, ROOT, out, ROOT / "case-studies" / args.case / "hostname_hints.json")
    real = [f for f in res["found"] if not f["wildcard_dns"]]
    print(res["tried"], "names tried,", len(res["found"]), "resolved,", len(real), "not wildcard", f"-> {out}/guess.md")


def cmd_assets_search(args):
    from . import assets
    conn = db.connect(args.db)
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    res = assets.service_search(conn, ROOT, args.subject, out, args.date)
    ops = [h for h, v in res["hosts"].items() if v["operator_subject"]]
    print(res["queries"], "queries,", res["results"], "policy-like results,", len(res["hosts"]), "hosts,",
          len(ops), "with subject as operator:", ", ".join(sorted(ops)[:20]))


def cmd_assets_aliases(args):
    from . import assets
    conn = db.connect(args.db)
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    sp = out / "search.json"
    search = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
    groups = assets.service_alias_candidates(assets.services(conn, args.subject, ROOT, args.date), search)
    (out / "service_alias_candidates.json").write_text(json.dumps(groups, ensure_ascii=False, indent=1), encoding="utf-8")
    for g in groups:
        print(" · ".join(g["members"]), "|", "; ".join(g["reasons"]))
    print(len(groups), "candidate groups ->", out / "service_alias_candidates.json",
          "(확정은 case-studies/<case>/service_aliases.json)")


def cmd_assets_apps(args):
    from . import assets
    conn = db.connect(args.db)
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    res = assets.app_targets(conn, ROOT, args.subject, out, args.date)
    for a in res["apps"]:
        print(a["priority"], a["priority_reason"], "|", a["app_id"], "|", a.get("title"), "|", a.get("developer"), "|",
              a.get("installs"), a.get("updated"), "|", "; ".join(a["services"]) or ",".join(a["via"]))
    print(len(res["apps"]), "apps ->", out / "app_targets.json")


def cmd_assets_apk(args):
    from . import apk
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    res = apk.run(args.app, out, Path(args.apk_dir), Path(args.tools_dir))
    for app_id in args.app:
        r = res["apps"][app_id]
        print(app_id, "|", r["result"], "|", len(r["hosts"]), "hosts |", ", ".join(r["registered_domains"])[:400], "|", r["error"] or "")
    print("->", out / "apk_hosts.json")


def cmd_assets_stale(args):
    from . import assets
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    res = assets.stale_records(out, args.date)
    for r in res["rows"]:
        lc = r["latest_cert"] or {}
        print(r["status"], "|", r["host"], r["ip"], "| 대상 명의 마지막", r["subject_cert_last"], "| 최근 인증서", lc.get("not_before"), lc.get("issuer"))
    print(len(res["rows"]), "hosts ->", out / "stale_records.json")


def cmd_assets_bands(args):
    from . import assets
    out = Path(args.out) if args.out else ROOT / "data/assets-private"
    res = assets.bands_run(out, args.date, whois=not args.no_whois)
    from collections import Counter
    grades = Counter(v.get("grade") for v in res["hosts"].values() if v.get("grade"))
    print(len(res["bands"]), "bands,", len(res["subject_registered_domains"]), "subject-registered domains,",
          dict(sorted(grades.items())), f"-> {out}/bands.md")


def cmd_attachments(args):
    from .names import canonical_name
    conn = db.connect(args.db)
    orgs = [f"org:{canonical_name(c)}" for c in args.company]
    rows = versions.run_attachments(conn, ROOT, orgs, VERSION_LINKS)
    versions.load(conn, VERSION_LINKS)
    print(len(rows), "attachment links,", len({r["url"] for r in rows}), "distinct URLs", f"-> {VERSION_LINKS}")


def cmd_versions(args):
    from .names import canonical_name
    conn = db.connect(args.db)
    orgs = [f"org:{canonical_name(c)}" for c in args.company]
    rows = versions.run(conn, ROOT, orgs, VERSION_LINKS, args.max)
    versions.load(conn, VERSION_LINKS)
    from collections import Counter
    print(len(rows), dict(Counter(r["how"] for r in rows)), dict(Counter(r["org_id"] for r in rows)), f"-> {VERSION_LINKS}")


def cmd_wayback(args):
    from .names import canonical_name
    conn = db.connect(args.db)
    orgs = [f"org:{canonical_name(c)}" for c in args.company]
    path = ROOT / "data/discovery/wayback.jsonl"
    rows = [r for r in wayback.plan(conn, orgs, path, args.per) if "error" not in r]
    done = {r["source_url"] for r in conn.execute("SELECT source_url FROM capture WHERE method = 'wayback'")}
    have = {(r["source_url"], r["collected_at"]) for r in conn.execute("SELECT source_url, collected_at FROM capture WHERE method = 'wayback'")}
    todo = [r for r in rows if (r["source_url"], f"{r['timestamp'][:4]}-{r['timestamp'][4:6]}-{r['timestamp'][6:8]}T"
                                f"{r['timestamp'][8:10]}:{r['timestamp'][10:12]}:{r['timestamp'][12:14]}+00:00") not in have]
    if args.limit:
        todo = todo[-args.limit:]  # 최근 보관본부터
    print(f"{len(rows)} snapshot(s), collecting {len(todo)}", flush=True)
    with collect.Collector(screenshot=False) as collector:
        for r in todo:
            meta = collector.capture(r["org_id"], r["source_url"], None, "discovered", archive=r)
            print(f"{meta['status']:6} {meta.get('doc_quality', '-'):12} {r['timestamp']} {r['source_url']} "
                  f"{meta.get('failure_reason') or ''}", flush=True)
    print(f"{collect.load_bundles(conn, collect.CAPTURES, ROOT)} bundle(s); run build to extract")


def cmd_appstore(args):
    """방침을 못 찾은 조직(또는 지정 조직)을 Google Play에서 찾는다."""
    from .names import canonical_name
    conn = db.connect(args.db)
    if args.company:
        orgs = [(f"org:{canonical_name(c)}", c) for c in args.company]
    else:  # 시드 대상 중 수집 성공 원문이 없는 조직
        have = {r[0] for r in conn.execute("SELECT DISTINCT org_id FROM capture WHERE status = 'ok'")}
        seen, orgs = set(), []
        for line in SEEDS.read_text(encoding="utf-8").splitlines():
            r = json.loads(line) if line.strip() else {}
            org = f"org:{canonical_name(r.get('org_name', ''))}"
            if r.get("seed_for") == args.seed_for and org not in have and org not in seen:
                seen.add(org)
                orgs.append((org, r["org_name"]))
    if args.limit:
        orgs = orgs[:args.limit]
    print(f"app store lookup for {len(orgs)} org(s)", flush=True)
    with discover.RenderFetcher() as rf:
        rows = appstore.run(rf, orgs, ROOT / "data/discovery/appstore.jsonl")
    n = appstore.load(conn, ROOT / "data/discovery/appstore.jsonl")
    print(f"{len(rows)} app(s) checked, {sum(1 for r in rows if r['developer_match'] and r['policy_url'])} policy URL(s) matched; {n} in DB")


def cmd_ego_capture(args):
    """자동 수집이 HTTP 차단으로 실패하고 성공한 적 없는 URL을 Ego Lite로 캡처한다(맥 로컬, 사람 확인 아래)."""
    conn = db.connect(args.db)
    rows = conn.execute(
        "SELECT org_id, source_url, MAX(failure_reason) AS reason FROM capture c WHERE c.status = 'failed' "
        "AND c.method = 'playwright' AND c.failure_reason LIKE ? AND c.source_url LIKE 'http%' AND NOT EXISTS "
        "(SELECT 1 FROM capture c2 WHERE c2.source_url = c.source_url AND c2.status = 'ok') GROUP BY source_url ORDER BY org_id",
        (f"%{args.reason}%",)).fetchall()
    skip = set(args.skip_org or [])
    targets = [(r["org_id"], r["source_url"]) for r in rows if r["org_id"][4:] not in skip]
    if args.limit:
        targets = targets[:args.limit]
    print(f"Ego Lite capture for {len(targets)} URL(s)", flush=True)
    metas, log = egolite.capture(targets)
    print(log.strip()[-2000:])
    for m in metas:
        print(f"{m['status']:6} {m.get('doc_quality', '-'):12} tables={m.get('tables', 0):<3} {m['org_id']} {m['requested_url']} "
              f"{m.get('failure_reason') or ''}")
    print(f"{collect.load_bundles(conn, collect.CAPTURES, ROOT)} bundle(s) in DB; raw/는 NAS로 올린 뒤 지운다")


def cmd_dedupe(args):
    print(f"{collect.dedupe_bundles(collect.CAPTURES)} bundle(s) deduplicated (text/tables identical to an earlier capture)")


def main(argv=None):
    p = argparse.ArgumentParser(prog="ppdb", description="개인정보처리방침 관계 DB")
    p.add_argument("--db", default=str(DEFAULT_DB))
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="빈 DB를 만들거나 스키마를 올린다").set_defaults(func=cmd_init)
    a = sub.add_parser("audit", help="1단계 기준선 실사 보고서")
    a.add_argument("--date", default=date.today().isoformat())
    a.add_argument("--origin-repo", default=str(ROOT.parent / "intranetDomain"),
                   help="원문 수집일 상한을 읽을 원본 레포. 없으면 기존 data/legacy/origin-provenance.json을 쓴다")
    a.set_defaults(func=cmd_audit)
    for name, func, help_ in (("import-legacy", cmd_import_legacy, "레거시 JSON을 candidate 주장으로 적재"),
                              ("build", cmd_build, "빈 DB부터 적재·검토 재적용·검사까지 한 번에")):
        s = sub.add_parser(name, help=help_)
        s.add_argument("json", nargs="?", default=str(LEGACY_JSON))
        s.set_defaults(func=func)
    d = sub.add_parser("discover", help="방침 URL 탐색(레거시 헤더·푸터 링크·흔한 경로). 외부 사이트에 요청한다")
    d.add_argument("--company", action="append", help="이 회사만(여러 번 지정 가능)")
    d.add_argument("--limit", type=int)
    d.add_argument("--workers", type=int, default=8)
    d.add_argument("--offline", action="store_true", help="네트워크 없이 레거시 헤더 URL만 기록")
    d.add_argument("--render", action="store_true", help="Playwright로 렌더링한 HTML에서 링크를 찾는다(JS 푸터용, 순차 실행)")
    d.add_argument("--missing-only", action="store_true", help="이전 탐색에서 링크를 못 찾은 조직만")
    d.add_argument("--unchecked", action="store_true", help="도메인은 있으나 아직 한 번도 탐색하지 않은 조직만(새 시드 등)")
    d.set_defaults(func=cmd_discover)
    co = sub.add_parser("collect", help="방침 페이지를 Playwright로 캡처해 번들을 만든다. 외부 사이트에 요청한다")
    co.add_argument("--company", action="append")
    co.add_argument("--via", action="append", choices=["legacy_header", "footer_link", "known_path", "manual", "version_link", "app_store",
                                                     "attachment", "search"])
    co.add_argument("--url", action="append", help="policy_source 대신 이 URL을 캡처(--company 하나 필요)")
    co.add_argument("--limit", type=int)
    co.add_argument("--status", action="append", choices=["active", "candidate"])
    co.add_argument("--skip-collected", action="store_true", help="이미 캡처한 URL은 건너뛴다")
    co.add_argument("--retry-failed", action="store_true", help="실패만 있고 성공한 적 없는 URL만 다시 시도한다")
    co.add_argument("--no-screenshot", action="store_true")
    co.set_defaults(func=cmd_collect)
    cr = sub.add_parser("case-report", help="수동 조사 사례별 판정 보고서")
    cr.add_argument("case", nargs="?", default="skplanet")
    cr.add_argument("--date", default=date.today().isoformat())
    cr.set_defaults(func=cmd_case_report)
    ct = sub.add_parser("case-timeline", help="처리 관계 사례의 버전별 기재 이력과 내부 확인 항목")
    ct.add_argument("case", nargs="?", default="skplanet")
    ct.add_argument("--date", default=date.today().isoformat())
    ct.set_defaults(func=cmd_case_timeline)
    pi = sub.add_parser("pilot", help="시범 수집: select(대상 선정) → collect → report")
    pi.add_argument("action", choices=["select", "collect", "report"])
    pi.add_argument("--name", default=date.today().strftime("%Y%m%d"))
    pi.add_argument("--no-screenshot", action="store_true")
    pi.set_defaults(func=cmd_pilot)
    df = sub.add_parser("diff", help="같은 방침 계열의 버전 간 변경 후보")
    df.add_argument("company")
    df.set_defaults(func=cmd_diff)
    rt = sub.add_parser("retable", help="raw/dom.html에서 tables.json을 다시 만든다(표 추출 JS 수정 후)")
    rt.add_argument("--reason", required=True)
    rt.add_argument("--capture", action="append")
    rt.set_defaults(func=cmd_retable)
    st = sub.add_parser("stats", help="DB 현황 보고서")
    st.add_argument("--date", default=date.today().isoformat())
    st.set_defaults(func=cmd_stats)
    ex = sub.add_parser("export-legacy", help="DB를 레거시 그래프 생성기 입력 형식으로 내보낸다")
    ex.add_argument("--as-of", default=date.today().isoformat())
    ex.set_defaults(func=cmd_export_legacy)
    ve = sub.add_parser("versions", help="수집한 방침 페이지에서 이전 버전 링크를 찾는다")
    ve.add_argument("--company", action="append", required=True)
    ve.add_argument("--max", type=int, default=12, help="방침 페이지당 최대 버전 수(최근 순)")
    ve.set_defaults(func=cmd_versions)
    asg = sub.add_parser("assets", help="서비스의 도메인·서버 후보(공개 자료만)")
    asg.add_argument("--subject", default="SK플래닛")
    asg.add_argument("--out", help="출력 폴더(기본 data/assets-private, gitignore)")
    asg.add_argument("--date", default=date.today().isoformat())
    asg.add_argument("--no-play", action="store_true")
    asg.set_defaults(func=cmd_assets)
    agu = sub.add_parser("assets-guess", help="사업 맥락 단어로 호스트 이름을 추측해 공개 DNS로 확인(와일드카드 인증서 뒤 호스트)")
    agu.add_argument("case", nargs="?", default="skplanet")
    agu.add_argument("--out")
    agu.set_defaults(func=cmd_assets_guess)
    ase = sub.add_parser("assets-search", help="서비스명 웹 검색으로 방침·약관 페이지를 찾아 운영자를 판정(운영자가 대상이면 수집 대상 등록)")
    ase.add_argument("--subject", default="SK플래닛")
    ase.add_argument("--out")
    ase.add_argument("--date", default=date.today().isoformat())
    ase.set_defaults(func=cmd_assets_search)
    aal = sub.add_parser("assets-aliases", help="같은 서비스로 보이는 서비스 노드 묶음 후보(확정은 사람이 service_aliases.json에)")
    aal.add_argument("--subject", default="SK플래닛")
    aal.add_argument("--out")
    aal.add_argument("--date", default=date.today().isoformat())
    aal.set_defaults(func=cmd_assets_aliases)
    aap = sub.add_parser("assets-apps", help="서비스 목록에서 앱 분석 대상을 고른다(소규모·방치 앱 우선, 대형·최근 관리 앱 제외)")
    aap.add_argument("--subject", default="SK플래닛")
    aap.add_argument("--out")
    aap.add_argument("--date", default=date.today().isoformat())
    aap.set_defaults(func=cmd_assets_apps)
    apk_p = sub.add_parser("assets-apk", help="공개 APK(APKPure)에서 호스트 이름만 뽑는다. 용량이 커서 클러스터에서만 실행")
    apk_p.add_argument("--app", action="append", required=True, help="패키지 이름(여러 번)")
    apk_p.add_argument("--out")
    apk_p.add_argument("--apk-dir", default="/data/apks")
    apk_p.add_argument("--tools-dir", default="/data/tools")
    apk_p.set_defaults(func=cmd_assets_apk)
    ast = sub.add_parser("assets-stale", help="대상 근거 호스트 중 DNS는 살아 있는데 최근 인증서가 없는 것(레코드만 남은 후보). crt.sh만 조회")
    ast.add_argument("--out")
    ast.add_argument("--date", default=date.today().isoformat())
    ast.set_defaults(func=cmd_assets_stale)
    abd = sub.add_parser("assets-bands", help="대상이 쓰는 /24(인증서·도메인 등록인·IP 등록 정보)와 그 안의 호스트. WHOIS는 43번 포트라 맥에서 실행")
    abd.add_argument("--out")
    abd.add_argument("--date", default=date.today().isoformat())
    abd.add_argument("--no-whois", action="store_true", help="WHOIS 캐시만 쓴다")
    abd.set_defaults(func=cmd_assets_bands)
    at = sub.add_parser("attachments", help="수집한 방침 본문이 넘긴 위탁·제공 목록 첨부(PDF·현황 페이지) 링크를 찾는다")
    at.add_argument("--company", action="append", required=True)
    at.set_defaults(func=cmd_attachments)
    wb = sub.add_parser("wayback", help="Wayback Machine 보관본으로 과거 버전을 캡처한다")
    wb.add_argument("--company", action="append", required=True)
    wb.add_argument("--per", choices=["year", "month"], default="year")
    wb.add_argument("--limit", type=int, help="URL 묶음 전체에서 최근 보관본 N개만")
    wb.set_defaults(func=cmd_wayback)
    ap = sub.add_parser("appstore", help="Google Play 앱 상세의 개인정보처리방침 링크로 방침 URL을 찾는다")
    ap.add_argument("--company", action="append")
    ap.add_argument("--seed-for", default="SK플래닛", help="--company가 없으면 이 시드 대상 중 원문이 없는 조직")
    ap.add_argument("--limit", type=int)
    ap.set_defaults(func=cmd_appstore)
    eg = sub.add_parser("ego-capture", help="차단(403 등)으로 실패한 URL을 Ego Lite로 캡처한다(맥 로컬)")
    eg.add_argument("--reason", default="HTTP 403")
    eg.add_argument("--skip-org", action="append", help="제외할 조직(정규화 이름)")
    eg.add_argument("--limit", type=int)
    eg.set_defaults(func=cmd_ego_capture)
    sub.add_parser("dedupe-bundles", help="같은 URL·같은 내용의 재수집 번들에서 text/tables를 지우고 원본을 가리킨다").set_defaults(func=cmd_dedupe)
    sub.add_parser("import-reviews", help="reviews.jsonl을 재적용").set_defaults(func=cmd_import_reviews)
    sub.add_parser("check", help="무결성 검사").set_defaults(func=cmd_check)
    q = sub.add_parser("query", help="기업 기준 유입·유출 조회")
    q.add_argument("company")
    q.add_argument("--direction", choices=["incoming", "outgoing", "via", "both"], default="both")
    q.add_argument("--kind", action="append")
    q.add_argument("--status", action="append", choices=["candidate", "needs_review", "verified", "rejected"])
    q.add_argument("--as-of", help="YYYY-MM-DD. 이 날짜까지 수집된 캡처 중 출처별 최신 것만")
    q.add_argument("--effective-on", help="YYYY-MM-DD. 이 날짜에 시행 중이던 버전(시행일 기준)만")
    q.add_argument("--include-low-quality", action="store_true")
    q.add_argument("--format", choices=["md", "json", "csv"], default="md")
    q.set_defaults(func=cmd_query)
    s = sub.add_parser("show", help="주장 하나의 근거·원문 맥락·검토 이력")
    s.add_argument("claim_id")
    s.add_argument("--context", type=int, default=2)
    s.set_defaults(func=cmd_show)
    r = sub.add_parser("review", help="검토 기록 추가(reviews.jsonl에도 기록)")
    r.add_argument("claim_id")
    r.add_argument("--decision", required=True, choices=list(reviews.DECISIONS))
    r.add_argument("--reviewer", required=True)
    r.add_argument("--quote", help="원문에서 그대로 복사한 근거 문자열")
    r.add_argument("--evidence", help="기존 evidence_id")
    r.add_argument("--note")
    r.set_defaults(func=cmd_review)
    args = p.parse_args(argv)
    return args.func(args) or 0

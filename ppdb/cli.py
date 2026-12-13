import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from . import audit, check, db, discover, legacy, query, reviews
from .util import DEFAULT_DB, DISCOVERY, LEGACY_JSON, POLICIES_DIR, PROVENANCE, QUALITY_OVERRIDES, REVIEWS, ROOT, SEEDS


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
    replayed = reviews.replay(conn, REVIEWS, ROOT)
    sources = discover.load(conn, DISCOVERY)
    sources += discover.load_seeds(conn, SEEDS)
    failures = check.run_checks(conn, ROOT)
    conn.close()
    for f in failures:
        print("FAIL", f)
    if failures:
        print(f"build failed; partial DB left at {tmp}")
        return 1
    os.replace(tmp, target)
    claims = sum(v for k, v in counts.items() if k.startswith("claims_"))
    print(f"{target}: {run_id}, {claims} claims, {replayed} reviews replayed, {sources} policy sources, check ok")
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True))
    return 0


def cmd_query(args):
    result = query.relations(db.connect(args.db), args.company, args.direction, args.kind, args.status,
                             args.as_of, args.include_low_quality)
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
    items, rows = discover.run(conn, DISCOVERY, args.limit, args.company, args.workers, not args.offline, ROOT)
    stats = discover.summarize(items, rows)
    n = discover.load(conn, DISCOVERY)
    print(json.dumps(stats, ensure_ascii=False), f"-> {DISCOVERY} ({len(rows)} rows; {n} sources in DB)")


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
    d.set_defaults(func=cmd_discover)
    sub.add_parser("import-reviews", help="reviews.jsonl을 재적용").set_defaults(func=cmd_import_reviews)
    sub.add_parser("check", help="무결성 검사").set_defaults(func=cmd_check)
    q = sub.add_parser("query", help="기업 기준 유입·유출 조회")
    q.add_argument("company")
    q.add_argument("--direction", choices=["incoming", "outgoing", "both"], default="both")
    q.add_argument("--kind", action="append")
    q.add_argument("--status", action="append", choices=["candidate", "needs_review", "verified", "rejected"])
    q.add_argument("--as-of", help="YYYY-MM-DD. 이 날짜까지 수집이 확인된 캡처의 주장만")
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

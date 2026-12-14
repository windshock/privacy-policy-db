"""같은 방침의 버전 간 변경 후보(5단계).

같은 조직·같은 방침 계열(호스트 + 날짜 접미사·쿼리를 뺀 경로)의 성공 캡처를 시행일(없으면 수집일) 순으로 놓고,
연속한 두 버전에서 같은 추출기 버전으로 뽑은 주장을 비교한다. 수집 실패·품질 미달 캡처는 비교에서 뺀다.
결과는 모두 candidate다. 사라진 주장도 관계 종료가 아니라 "방침에서 빠진 후보"다.
"""
import re
from urllib.parse import urlsplit

from .util import stable_id

LOW_QUALITY = ("not_policy", "error_page", "wrong_company")


def family(url: str) -> str:
    parts = urlsplit(url or "")
    path = re.sub(r"[_-]?\d{6,8}(?=\.[a-z]+$|$)", "", parts.path)
    return f"{(parts.hostname or '').lower().removeprefix('www.')}{path}"


def _norm(value):
    return " ".join((value or "").split())


def _claims(conn, capture_id):
    """{상대 조직: {(유형, 업무·목적)}}. 같은 표가 버전마다 다른 유형으로 읽혀도 상대 기준으로 비교한다."""
    out = {}
    for c in conn.execute("SELECT kind, to_org_id, task, purpose FROM claim WHERE capture_id = ? AND origin = 'extractor'",
                          (capture_id,)):
        out.setdefault(c["to_org_id"], set()).add((c["kind"], _norm(c["task"] or c["purpose"])))
    return out


def versions(conn, org_id):
    """{계열: [캡처, ...]} 시행일·수집일 순."""
    caps = conn.execute("SELECT c.capture_id, c.source_url, c.effective_at, c.collected_at, c.collector_version "
                        "FROM capture c JOIN document d ON d.sha256 = c.sha256 WHERE c.org_id = ? AND c.status = 'ok' "
                        "AND c.method != 'legacy' AND d.doc_quality NOT IN (" + ",".join("?" * len(LOW_QUALITY)) + ")",
                        (org_id, *LOW_QUALITY)).fetchall()
    groups = {}
    for c in caps:
        groups.setdefault(family(c["source_url"]), []).append(c)
    for caps in groups.values():
        caps.sort(key=lambda c: (c["effective_at"] or c["collected_at"][:10], c["collected_at"]))
    return groups


def run(conn):
    n = 0
    with conn:
        conn.execute("DELETE FROM change_candidate")
        orgs = [r["org_id"] for r in conn.execute("SELECT DISTINCT org_id FROM capture WHERE method != 'legacy'")]
        for org in orgs:
            for fam, caps in versions(conn, org).items():
                for prev, nxt in zip(caps, caps[1:]):
                    a, b = _claims(conn, prev["capture_id"]), _claims(conn, nxt["capture_id"])
                    if not a and not b:
                        continue
                    for to_org in sorted(set(a) | set(b)):
                        kinds_a = sorted({k for k, _ in a.get(to_org, ())})
                        kinds_b = sorted({k for k, _ in b.get(to_org, ())})
                        if to_org not in a:
                            change, kind = "added", ",".join(kinds_b)
                        elif to_org not in b:
                            change, kind = "removed", ",".join(kinds_a)
                        elif a[to_org] != b[to_org]:
                            change = "changed"
                            kind = ",".join(kinds_b) if kinds_a == kinds_b else f"{','.join(kinds_a)}→{','.join(kinds_b)}"
                        else:
                            continue
                        conn.execute("INSERT OR IGNORE INTO change_candidate (change_id, org_id, source_url, prev_capture_id, "
                                     "next_capture_id, to_org_id, kind, change_type, status) "
                                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'candidate')",
                                     (stable_id("chg", prev["capture_id"], nxt["capture_id"], to_org), org,
                                      nxt["source_url"], prev["capture_id"], nxt["capture_id"], to_org, kind, change))
                        n += 1
    return n


def report(conn, org_id):
    rows = conn.execute(
        "SELECT ch.*, p.effective_at AS prev_eff, p.collected_at AS prev_col, x.effective_at AS next_eff, "
        "x.collected_at AS next_col, p.source_url AS prev_url, o.canonical_name AS to_name FROM change_candidate ch "
        "JOIN capture p ON p.capture_id = ch.prev_capture_id JOIN capture x ON x.capture_id = ch.next_capture_id "
        "JOIN organization o ON o.org_id = ch.to_org_id WHERE ch.org_id = ? "
        "ORDER BY x.effective_at, ch.change_type, ch.kind, o.canonical_name", (org_id,)).fetchall()
    return [dict(r) for r in rows]

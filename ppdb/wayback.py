"""Wayback Machine 보관본으로 과거 버전을 모은다(3단계 과거 버전).

CDX API에서 원래 URL의 HTTP 200 보관본을 해마다 하나씩 고르고, 툴바 없는 원본(`id_`) 주소로 캡처한다.
캡처는 method=wayback, 수집 시각=보관 시각, source_url=원래 URL로 기록해 실제 페이지와 같은 방침 계열로 묶는다.
"""
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import VERSION

CDX = "http://web.archive.org/cdx/search/cdx"


def snapshots(url: str, per="year", timeout=30):
    collapse = {"year": "timestamp:4", "month": "timestamp:6"}[per]
    query = urllib.parse.urlencode({"url": url, "output": "json", "filter": "statuscode:200", "collapse": collapse,
                                    "fl": "timestamp,original,digest"})
    req = urllib.request.Request(f"{CDX}?{query}", headers={"User-Agent": f"ppdb-wayback/{VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        rows = json.loads(resp.read().decode("utf-8") or "[]")
    out, seen = [], set()
    for ts, original, digest in rows[1:]:
        if digest in seen:
            continue  # 내용이 같은 보관본은 하나만
        seen.add(digest)
        out.append({"timestamp": ts, "original": original, "digest": digest,
                    "url": f"https://web.archive.org/web/{ts}id_/{original}"})
    return out


def plan(conn, orgs, out_path: Path, per="year"):
    rows, now = [], datetime.now(timezone.utc).isoformat(timespec="seconds")
    urls = conn.execute("SELECT DISTINCT org_id, source_url FROM capture WHERE method = 'playwright' AND status = 'ok' "
                        "AND org_id IN (%s)" % ",".join("?" * len(orgs)), orgs).fetchall()
    for u in urls:
        try:
            snaps = snapshots(u["source_url"], per)
        except Exception as exc:
            rows.append({"org_id": u["org_id"], "source_url": u["source_url"], "error": str(exc)[:200], "checked_at": now})
            continue
        rows += [{"org_id": u["org_id"], "source_url": u["source_url"], **s, "checked_at": now} for s in snaps]
    with out_path.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows

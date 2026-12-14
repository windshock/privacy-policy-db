"""방침 페이지의 '이전 방침' 링크·선택 목록에서 과거 버전 URL을 찾는다(3단계 과거 버전).

같은 호스트의 링크 중 문구가 버전처럼 보이는 것(날짜, 이전, 개정, N차)을 고른다. 선택 목록(<option>)은 값이 URL이거나,
같은 방침 계열의 다른 URL에서 본 쿼리 파라미터 값과 같은 형식일 때만 URL로 만든다(예: SKT seqNo).
PDF는 아직 수집하지 못하므로 건너뛰고 기록한다. 결과는 data/discovery/version_links.jsonl에 추가한다.
"""
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from .changes import family
from .util import stable_id

# 본문이 위탁·제3자 제공 목록을 첨부(PDF)나 별도 페이지로 넘기는 링크. 예: SKT '[개인정보 처리 위탁]' PDF(2024-01 이전),
# 세이브더칠드런 '개인정보 처리 위탁현황 자세히보기'(2023-05 이후).
ATTACH_TOPIC = re.compile(r"위탁|수탁|제3자|제공받는|Consignment|third.?part", re.I)
ATTACH_LINK = re.compile(r"현황|목록|자세히|보기|첨부|다운|\[|Attachment", re.I)


def find_attachments(page_url: str, dom: str):
    """[(url, label)] — 위탁·제공 목록으로 가는 PDF 또는 '현황 보기' 링크."""
    parser = _Links()
    try:
        parser.feed(dom)
    except Exception:
        pass
    out, seen = [], {page_url}
    for href, text in parser.links:
        if not href or href.startswith(("javascript:", "#", "mailto:", "tel:")):
            continue
        url = urljoin(page_url, href)
        if urlsplit(url).scheme not in ("http", "https") or url in seen:
            continue
        is_pdf = urlsplit(url).path.lower().endswith(".pdf")
        if ATTACH_TOPIC.search(text + " " + href) and (is_pdf or ATTACH_LINK.search(text)) and not VERSION_TEXT.search(text):
            seen.add(url)
            out.append((url, text[:80]))
    return out


def run_attachments(conn, root: Path, orgs, out_path: Path):
    """수집한 방침 버전마다 첨부 링크를 찾아 version_links.jsonl에 how=attachment로 남긴다(부모 캡처 포함)."""
    caps = conn.execute("SELECT capture_id, org_id, source_url, final_url, bundle_path FROM capture "
                        "WHERE method IN ('playwright', 'wayback') AND status = 'ok' AND org_id IN (%s)"
                        % ",".join("?" * len(orgs)), orgs).fetchall()
    rows, now = [], datetime.now(timezone.utc).isoformat(timespec="seconds")
    for c in caps:
        dom_path = root / c["bundle_path"] / "raw/dom.html"
        if not dom_path.exists():
            continue
        base = c["final_url"] or c["source_url"]
        if "web.archive.org/web/" in base:
            continue  # 보관본의 첨부는 원래 URL이 아니라 보관 주소라 계열이 섞인다
        for url, label in find_attachments(base, dom_path.read_text(encoding="utf-8", errors="replace")):
            rows.append({"org_id": c["org_id"], "url": url, "label": label, "how": "attachment",
                         "from_capture": c["capture_id"], "status": "candidate", "checked_at": now})
    with out_path.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows


def attachment_parents(path: Path):
    """{첨부 URL: {부모 capture_id, ...}}"""
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("how") == "attachment":
                    out.setdefault(r["url"], set()).add(r["from_capture"])
    return out


VERSION_TEXT = re.compile(r"(19|20)\d{2}\s*[.\-년/]\s*\d{1,2}|이전|과거|개정|변경\s*전|\d+\s*차|\bver", re.I)


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.options, self._href, self._opt, self._text = [], [], None, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            self._href, self._text = a.get("href"), []
        elif tag == "option":
            self._opt, self._text = a.get("value"), []

    def handle_data(self, data):
        if self._href is not None or self._opt is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        text = " ".join(" ".join(self._text).split())
        if tag == "a" and self._href is not None:
            self.links.append((self._href, text))
            self._href = None
        elif tag == "option" and self._opt is not None:
            self.options.append((self._opt, text))
            self._opt = None


def find_versions(page_url: str, dom: str, sibling_urls=()):
    """[(url, label, how)] — how는 link, option_url, option_param, pdf 중 하나(예전 기록의 skipped_pdf는 수집하지 않은 PDF)."""
    parser = _Links()
    try:
        parser.feed(dom)
    except Exception:
        pass
    host = urlsplit(page_url).hostname
    out, seen = [], {page_url}
    for href, text in parser.links:
        if not href or href.startswith(("javascript:", "#", "mailto:")) or not VERSION_TEXT.search(text):
            continue
        url = urljoin(page_url, href)
        if urlsplit(url).hostname != host or url in seen:
            continue
        seen.add(url)
        out.append((url, text[:80], "pdf" if url.lower().endswith(".pdf") else "link"))
    # 같은 계열 URL에 붙어 있던 쿼리 파라미터(예: seqNo=91)를 선택 목록 값에 적용한다.
    params = {k for u in sibling_urls if family(u) == family(page_url) for k, _ in parse_qsl(urlsplit(u).query)}
    params -= {k for k, _ in parse_qsl(urlsplit(page_url).query)}
    for value, text in parser.options:
        if not value or not VERSION_TEXT.search(text):
            continue
        if value.startswith(("/", "http")):
            url, how = urljoin(page_url, value), "option_url"
        elif params and re.fullmatch(r"[\w.-]{1,40}", value):
            parts = urlsplit(page_url)
            query = parse_qsl(parts.query) + [(sorted(params)[0], value)]
            url, how = urlunsplit(parts._replace(query=urlencode(query))), "option_param"
        else:
            continue
        if urlsplit(url).hostname == host and url not in seen:
            seen.add(url)
            out.append((url, text[:80], how))
    return out


def run(conn, root: Path, orgs, out_path: Path, max_versions=12):
    caps = conn.execute("SELECT capture_id, org_id, source_url, final_url, bundle_path FROM capture "
                        "WHERE method = 'playwright' AND status = 'ok' AND org_id IN (%s)" % ",".join("?" * len(orgs)),
                        orgs).fetchall()
    all_urls = [c["source_url"] for c in conn.execute("SELECT source_url FROM capture WHERE source_url IS NOT NULL")]
    all_urls += [r["url"] for r in conn.execute("SELECT url FROM policy_source")]
    rows, now = [], datetime.now(timezone.utc).isoformat(timespec="seconds")
    for c in caps:
        dom_path = root / c["bundle_path"] / "raw/dom.html"
        if not dom_path.exists():
            continue
        found = find_versions(c["final_url"] or c["source_url"], dom_path.read_text(encoding="utf-8"), all_urls)
        kept = found[:max_versions]
        for url, label, how in kept:
            rows.append({"org_id": c["org_id"], "url": url, "label": label, "how": how, "from_capture": c["capture_id"],
                         "status": "rejected" if how == "skipped_pdf" else "candidate", "checked_at": now})
    with out_path.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows


def load(conn, path: Path):
    if not path.exists():
        return 0
    latest = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            from .names import canonical_name
            r["org_id"] = f"org:{canonical_name(r['org_id'][4:]) or r['org_id'][4:]}"
            latest[(r["org_id"], r["url"])] = r
    with conn:
        for (org, url), r in latest.items():
            note = f"{r['how']}: '{r['label']}' (from {r['from_capture']}, checked {r['checked_at']})"
            if r["how"] == "skipped_pdf":
                note += "; PDF는 아직 수집하지 않음"
            via = "attachment" if r["how"] == "attachment" else "version_link"
            if via == "attachment":
                note = f"attachment: '{r['label']}' (from {r['from_capture']}, checked {r['checked_at']})"
            conn.execute("INSERT OR IGNORE INTO policy_source (source_id, org_id, url, discovered_via, domain_match, status, note) "
                         "VALUES (?, ?, ?, ?, 1, ?, ?)", (stable_id("src", org, url), org, url, via, r["status"], note))
    return len(latest)


LABEL_DATE = re.compile(r"((?:19|20)\d{2})\s*[.\-년/]\s*(\d{1,2})\s*[.\-월/]\s*(\d{1,2})")


def apply_label_dates(conn, path: Path):
    """버전 링크 문구의 첫 날짜(적용 시작일)를 그 링크로 수집한 캡처의 시행일로 쓴다. 본문 추출보다 우선한다."""
    if not path.exists():
        return 0
    labels = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            m = LABEL_DATE.search(r["label"])
            if m:
                y, mo, d = (int(x) for x in m.groups())
                if 1 <= mo <= 12 and 1 <= d <= 31:
                    labels[r["url"]] = (f"{y:04d}-{mo:02d}-{d:02d}", r["label"])
    n = 0
    with conn:
        for url, (date, label) in labels.items():
            n += conn.execute("UPDATE capture SET effective_at = ?, effective_at_basis = ? WHERE source_url = ? "
                              "AND method != 'legacy'", (date, f"version label: '{label[:60]}'", url)).rowcount
    return n

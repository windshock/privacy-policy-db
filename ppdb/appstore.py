"""앱스토어(Google Play)에서 조직의 앱 개인정보처리방침 URL을 찾는다(URL 탐색 4단계).

검색 결과 상위 앱의 상세 페이지에서 개발자 이름·웹사이트·방침 링크를 읽고, 개발자 이름이 조직과 맞을 때만 후보로 남긴다.
결과는 data/discovery/appstore.jsonl에 추가하고 build 때 policy_source(discovered_via=app_store)로 적재한다.
"""
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, quote, urljoin, urlsplit

from .names import canonical_name
from .util import stable_id

PLAY = "https://play.google.com"
GOOGLE_HOSTS = re.compile(r"(^|\.)(google\.com|googleusercontent\.com|gstatic\.com|youtube\.com|android\.com)$")


class _Anchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.items.append((self._href, " ".join(" ".join(self._text).split())))
            self._href = None


def anchors(html, base):
    p = _Anchors()
    try:
        p.feed(html)
    except Exception:
        pass
    return [(urljoin(base, h), t) for h, t in p.items if h]


def unwrap(url):
    """구글 리디렉트(https://www.google.com/url?q=...)를 실제 주소로 푼다."""
    parts = urlsplit(url)
    if parts.hostname and parts.hostname.endswith("google.com") and parts.path == "/url":
        return parse_qs(parts.query).get("q", [url])[0]
    return url


def app_ids(search_html):
    ids = []
    for m in re.finditer(r"/store/apps/details\?id=([\w.]+)", search_html):
        if m.group(1) not in ids:
            ids.append(m.group(1))
    return ids


def app_details(detail_html, url):
    links = [(unwrap(h), t) for h, t in anchors(detail_html, url)]
    developer = next((t for h, t in links if re.search(r"/store/apps/(dev|developer)\?id=", h) and t), None)
    policy = next((h for h, t in links if re.search(r"개인정보\s*처리\s*방침|privacy", t, re.I) and h.startswith(("http://", "https://"))
                   and not GOOGLE_HOSTS.search(urlsplit(h).hostname or "")), None)
    website = next((h for h, t in links if re.search(r"웹사이트|website", t, re.I)
                    and not GOOGLE_HOSTS.search(urlsplit(h).hostname or "")), None)
    return {"developer": developer, "policy_url": policy, "website": website}


def name_matches(org_name, developer):
    a, b = canonical_name(org_name), canonical_name(developer or "")
    a = re.sub(r"[\s().,]|주식회사|inc|corp|co|ltd", "", a.lower())
    b = re.sub(r"[\s().,]|주식회사|inc|corp|co|ltd", "", b.lower())
    return bool(a and b and (a in b or b in a))


def run(fetcher, orgs, out_path: Path, per_org=3):
    """orgs: [(org_id, 이름)]. fetcher는 discover.RenderFetcher(렌더링된 HTML을 돌려줌)."""
    rows, now = [], datetime.now(timezone.utc).isoformat(timespec="seconds")
    for org_id, name in orgs:
        search_url = f"{PLAY}/store/search?q={quote(name)}&c=apps&hl=ko&gl=KR"
        res = fetcher.get(search_url)
        for app_id in app_ids(res.get("text") or "")[:per_org]:
            detail_url = f"{PLAY}/store/apps/details?id={app_id}&hl=ko&gl=KR"
            det = app_details(fetcher.get(detail_url).get("text") or "", detail_url)
            match = name_matches(name, det["developer"])
            row = {"org_id": org_id, "org_name": name, "query": search_url, "app_id": app_id, **det,
                   "developer_match": match, "checked_at": now}
            rows.append(row)
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return rows


def load(conn, path: Path):
    if not path.exists():
        return 0
    n = 0
    with conn:
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line) if line.strip() else {}
            if not r.get("policy_url") or not r.get("developer_match"):
                continue
            r["org_id"] = f"org:{canonical_name(r['org_id'][4:]) or r['org_id'][4:]}"
            conn.execute("INSERT OR IGNORE INTO organization (org_id, canonical_name) VALUES (?, ?)", (r["org_id"], r["org_id"][4:]))
            conn.execute("INSERT OR IGNORE INTO policy_source (source_id, org_id, url, discovered_via, domain_match, status, note) "
                         "VALUES (?, ?, ?, 'app_store', NULL, 'candidate', ?)",
                         (stable_id("src", r["org_id"], r["policy_url"]), r["org_id"], r["policy_url"],
                          f"Google Play {r['app_id']} 개발자 '{r['developer']}' 방침 링크 (checked {r['checked_at']})"))
            n += 1
    return n

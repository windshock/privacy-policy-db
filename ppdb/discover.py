"""방침 URL 탐색 1~3단계: 레거시 헤더 → 홈페이지 푸터 링크 → 흔한 경로.

페이지를 렌더링하지 않는다(정적 HTML만). 결과는 data/discovery/policy_sources.jsonl에 추가하고,
DB 빌드 때 policy_source 테이블로 적재한다. 검색 엔진·앱스토어 탐색은 아직 없다.
"""
import json
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from . import VERSION
from .names import canonical_name
from .rawtext import parse_header, source_url
from .util import ROOT, stable_id

USER_AGENT = f"ppdb-discover/{VERSION} (public privacy-policy research; low rate)"
LINK_TEXT = re.compile(r"개인\s*정보\s*(처리|취급)\s*방침|privacy\s*policy|privacy\s*notice", re.I)
POLICY_TITLE = re.compile(r"개인\s*정보\s*(처리|취급)\s*방침")
KNOWN_PATHS = ("/privacy", "/privacy.html", "/policy/privacy", "/policy/privacy.html", "/privacy-policy",
               "/privacyPolicy", "/info/privacy", "/kor/privacy.html", "/policy/privacyPolicy.do")
MAX_BYTES = 3_000_000


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self._href, self._text = attrs.get("href"), [attrs.get("title") or ""]
        elif tag == "img" and self._href is not None:
            self._text.append(attrs.get("alt") or "")

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join(t.strip() for t in self._text if t.strip())))
            self._href = None


def footer_links(html: str, base_url: str):
    """'개인정보처리방침' 표기 링크. 같은 링크는 한 번만."""
    parser = _Links()
    try:
        parser.feed(html)
    except Exception:  # 깨진 HTML: 지금까지 모은 링크만 쓴다
        pass
    seen, out = set(), []
    for href, text in parser.links:
        if not href or href.strip().lower().startswith(("javascript", "mailto:", "tel:", "#")) or not LINK_TEXT.search(text):
            continue
        url = urljoin(base_url, href.strip())
        if not url.startswith(("http://", "https://")) or "javascript" in url.lower():
            continue
        if url not in seen:
            seen.add(url)
            out.append((url, text[:80]))
    return out


def decode(body: bytes, content_type: str) -> str:
    m = re.search(r"charset=([\w-]+)", content_type or "", re.I) or \
        re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", body[:4096], re.I)
    declared = m.group(1).decode() if m and isinstance(m.group(1), bytes) else (m.group(1) if m else None)
    for enc in filter(None, (declared, "utf-8", "cp949")):
        try:
            return body.decode("euc-kr" if enc.lower() in ("ks_c_5601-1987", "ksc5601") else enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return body.decode("utf-8", errors="replace")


def host_matches(url: str, domain: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    domain = (urlsplit("//" + domain).hostname or domain).lower().removeprefix("www.")
    return host == domain or host.endswith("." + domain)


class Fetcher:
    """도메인별로 최소 간격을 두고 GET한다. 우회 기법(헤더 위장, 재시도 폭주)은 쓰지 않는다."""

    def __init__(self, min_interval=1.0, timeout=10.0):
        self.min_interval, self.timeout = min_interval, timeout
        self._last, self._lock = {}, threading.Lock()

    def _wait(self, host):
        with self._lock:
            now = time.monotonic()
            delay = self._last.get(host, 0) + self.min_interval - now
            self._last[host] = max(now, self._last.get(host, 0) + self.min_interval)
        if delay > 0:
            time.sleep(delay)

    def get(self, url):
        self._wait(urlsplit(url).hostname or "")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.5"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read(MAX_BYTES)
                return {"status": resp.status, "final_url": resp.geturl(),
                        "text": decode(body, resp.headers.get("Content-Type", ""))}
        except urllib.error.HTTPError as exc:
            return {"status": exc.code, "final_url": url, "text": "", "error": f"HTTP {exc.code}"}
        except Exception as exc:  # 네트워크 오류는 결과로 기록한다
            return {"status": None, "final_url": url, "text": "", "error": f"{type(exc).__name__}: {exc}"[:200]}


class RenderFetcher:
    """Playwright로 렌더링한 HTML을 돌려준다. JS로 푸터를 그리는 사이트용.

    isolated=True(기본)이면 URL마다 별도 작업 프로세스(ppdb.worker)에서 렌더링하고, 제한 시간을 넘기면 프로세스째 끊는다.
    """
    label = "rendered"

    def __init__(self, min_interval=1.0, timeout=20000, isolated=True, hard_limit=90):
        self.min_interval, self.timeout, self.isolated, self.hard_limit = min_interval, timeout, isolated, hard_limit
        self._last = {}

    def __enter__(self):
        if self.isolated:
            return self
        from playwright.sync_api import sync_playwright
        from .collect import COLLECTOR_VERSION
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        probe = self._browser.new_context()
        ua = f"{probe.new_page().evaluate('navigator.userAgent')} {COLLECTOR_VERSION}"
        probe.close()
        self._context = self._browser.new_context(locale="ko-KR", user_agent=ua)
        return self

    def __exit__(self, *exc):
        if not self.isolated:
            self._browser.close()
            self._pw.stop()

    def get(self, url):
        host = urlsplit(url).hostname or ""
        wait = self._last.get(host, 0) + self.min_interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last[host] = time.monotonic()
        if self.isolated:
            from .worker import run_isolated
            ok, result = run_isolated(["render", url], self.hard_limit)
            return result if ok else {"status": None, "final_url": url, "text": "", "error": result}
        page = self._context.new_page()
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
            try:
                page.wait_for_load_state("networkidle", timeout=8000)
            except Exception:
                pass
            html = "".join(f.content() for f in page.frames if not f.is_detached())
            return {"status": resp.status if resp else None, "final_url": page.url, "text": html}
        except Exception as exc:
            return {"status": None, "final_url": url, "text": "", "error": f"{type(exc).__name__}: {str(exc).splitlines()[0]}"[:200]}
        finally:
            page.close()


def targets(root: Path = ROOT, conn=None):
    """org_id -> {name, domains, header_urls}. 도메인은 results.json과 원문 DOMAIN 헤더에서 모은다."""
    out = {}

    def entry(name):
        canon = canonical_name(name)
        if not canon:
            return None
        return out.setdefault(f"org:{canon}", {"name": canon, "domains": [], "header_urls": []})

    results = root / "data/domain-resolution/results.json"
    if results.exists():
        for row in json.loads(results.read_text(encoding="utf-8")):
            e = entry(row.get("company"))
            if e is not None and row.get("domain") and row["domain"] not in e["domains"]:
                e["domains"].append(row["domain"])
    seeds = root / "data/discovery/seeds.jsonl"
    if seeds.exists():
        for line in seeds.read_text(encoding="utf-8").splitlines():
            row = json.loads(line) if line.strip() else {}
            from .resolve import plausible_org_name
            e = entry(row.get("org_name")) if row.get("domain") and plausible_org_name(row.get("org_name")) else None
            if e is not None and row["domain"] not in e["domains"]:
                e["domains"].append(row["domain"])
    if conn is not None:
        for row in conn.execute("SELECT c.org_id, d.raw_path FROM capture c JOIN document d ON d.sha256 = c.sha256"):
            header = parse_header((root / row["raw_path"]).read_text(encoding="utf-8"))
            e = out.setdefault(row["org_id"], {"name": row["org_id"][4:], "domains": [], "header_urls": []})
            domain = (header.get("domain") or "").strip()
            if domain and domain not in e["domains"]:
                e["domains"].append(domain)
            url, _ = source_url(header)
            if url and url not in e["header_urls"]:
                e["header_urls"].append(url)
    return out


def discover_org(org_id, info, fetcher, network=True):
    mode = getattr(fetcher, "label", "static")
    now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    found = [{"org_id": org_id, "url": u, "discovered_via": "legacy_header",
              "domain_match": int(any(host_matches(u, d) for d in info["domains"])) if info["domains"] else None,
              "status": "candidate", "note": "레거시 원문 헤더. 현재 응답은 확인하지 않음", "checked_at": now()}
             for u in info["header_urls"]]
    if not network:
        return found
    for domain in info["domains"][:2]:
        home = fetcher.get(f"https://{domain}/")
        if home["status"] is None or home["status"] >= 400:
            home = fetcher.get(f"http://{domain}/")
        links = footer_links(home["text"], home["final_url"]) if home["text"] else []
        for url, text in links:
            match = host_matches(url, domain) or host_matches(home["final_url"], urlsplit(url).hostname or "")
            found.append({"org_id": org_id, "url": url, "discovered_via": "footer_link", "domain_match": int(match),
                          "status": "active" if match else "candidate",
                          "note": f"링크 문구 '{text}'; 홈 {home['final_url']} HTTP {home['status']} ({mode})",
                          "checked_at": now()})
        if links:
            continue
        # 렌더링 모드에서는 흔한 경로를 다시 열지 않는다(정적 탐색에서 이미 시도했고, 렌더링은 느리다).
        for path in (KNOWN_PATHS if mode == "static" else ()):
            page = fetcher.get(urljoin(home["final_url"] if home["text"] else f"https://{domain}/", path))
            if page["status"] == 200 and POLICY_TITLE.search(page["text"]):
                found.append({"org_id": org_id, "url": page["final_url"], "discovered_via": "known_path",
                              "domain_match": int(host_matches(page["final_url"], domain)), "status": "candidate",
                              "note": f"경로 {path}에서 방침 표제 확인", "checked_at": now()})
                break
        else:
            reason = home.get("error") or (f"HTTP {home['status']}" if home["status"] else "응답 없음")
            found.append({"org_id": org_id, "url": f"https://{domain}/", "discovered_via": "footer_link",
                          "domain_match": 1, "status": "gone" if home["status"] is None else "rejected",
                          "note": f"방침 링크 못 찾음({reason}). " + ("정적 HTML만 확인했으므로 JS 렌더링 필요 가능"
                                                                     if mode == "static" else "렌더링 후에도 링크 없음"),
                          "checked_at": now()})
    return found


def orgs_without_link(path: Path):
    """탐색 기록상 푸터·흔한 경로로 URL을 못 찾은 조직(도메인 응답은 있었음)."""
    if not path.exists():
        return set()
    found, failed = set(), set()
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line) if line.strip() else None
        if not r or r["discovered_via"] == "legacy_header":
            continue
        (found if r["status"] in ("active", "candidate") else failed if r["status"] == "rejected" else set()).add(r["org_id"])
    return failed - found


def run(conn, out_path: Path, limit=None, only=None, workers=8, network=True, root: Path = ROOT, fetcher=None,
        render=False, missing_only=False, unchecked=False):
    all_targets = targets(root, conn)
    items = sorted(all_targets.items())
    if only:
        wanted = {f"org:{canonical_name(n)}" for n in only}
        items = [i for i in items if i[0] in wanted]
    if missing_only:
        items = [i for i in items if i[0] in orgs_without_link(out_path)]
    if unchecked:
        checked = {json.loads(l)["org_id"] for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()} \
            if out_path.exists() else set()
        items = [i for i in items if i[0] not in checked and i[1]["domains"]]
    if limit:
        items = items[:limit]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    def save(batch):  # 조직마다 바로 기록해 중단돼도 결과가 남는다
        rows.extend(batch)
        with out_path.open("a", encoding="utf-8") as f:
            for row in batch:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    if render:
        with RenderFetcher() as rf:  # Playwright 동기 API는 스레드 간 공유할 수 없다
            for n, kv in enumerate(items, 1):
                save([r for r in discover_org(kv[0], kv[1], rf, network) if r["discovered_via"] != "legacy_header"])
                print(f"[{n}/{len(items)}] {kv[0]}", flush=True)
    else:
        fetcher = fetcher or Fetcher()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for batch in pool.map(lambda kv: discover_org(kv[0], kv[1], fetcher, network), items):
                save(batch)
    return items, rows


def load(conn, path: Path):
    """JSONL을 policy_source로 적재한다. 같은 (org, url)은 마지막 기록이 이긴다."""
    if not path.exists():
        return 0
    latest = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            row["org_id"] = f"org:{canonical_name(row['org_id'][4:]) or row['org_id'][4:]}"
            latest[(row["org_id"], row["url"])] = row
    with conn:
        for (org_id, url), row in latest.items():
            conn.execute("INSERT OR IGNORE INTO organization (org_id, canonical_name) VALUES (?, ?)", (org_id, org_id[4:]))
            conn.execute("INSERT OR REPLACE INTO policy_source (source_id, org_id, url, discovered_via, domain_match, "
                         "status, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (stable_id("src", org_id, url), org_id, url, row["discovered_via"], row["domain_match"],
                          row["status"], f"{row.get('note') or ''} (checked {row.get('checked_at')})"))
    return len(latest)


def summarize(items, rows):
    by_org = {}
    for r in rows:
        by_org.setdefault(r["org_id"], []).append(r)
    good = lambda r: r["status"] in ("active", "candidate") and r["discovered_via"] != "legacy_header"
    stats = {
        "orgs": len(items),
        "orgs_with_domain": sum(1 for _, i in items if i["domains"]),
        "orgs_with_legacy_header_url": sum(1 for _, i in items if i["header_urls"]),
        "orgs_found_footer_link": sum(1 for rs in by_org.values() if any(good(r) and r["discovered_via"] == "footer_link" for r in rs)),
        "orgs_found_known_path": sum(1 for rs in by_org.values() if any(good(r) and r["discovered_via"] == "known_path" for r in rs)
                                     and not any(good(r) and r["discovered_via"] == "footer_link" for r in rs)),
        "orgs_unreachable": sum(1 for rs in by_org.values() if any(r["status"] == "gone" for r in rs) and not any(good(r) for r in rs)),
        "orgs_no_link_static": sum(1 for rs in by_org.values() if any(r["status"] == "rejected" for r in rs) and not any(good(r) for r in rs)),
    }
    stats["orgs_with_any_url"] = sum(1 for rs in by_org.values() if any(r["status"] in ("active", "candidate") for r in rs))
    return stats


def load_seeds(conn, path: Path):
    """역방향 시드(수동 조사 등에서 온 방침 URL)를 policy_source(discovered_via=manual)로 적재한다."""
    if not path.exists():
        return 0
    n = 0
    with conn:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if not row.get("url"):
                continue  # 도메인만 있는 시드는 discover 대상이다
            canon = canonical_name(row["org_name"])
            org_id = f"org:{canon}"
            conn.execute("INSERT OR IGNORE INTO organization (org_id, canonical_name) VALUES (?, ?)", (org_id, canon))
            note = (f"seed for {row['seed_for']} ({row['seed_reason']}, {row['version_hint']}); "
                    f"{row['source_ref']} (added {row['added_at']})")
            conn.execute("INSERT OR IGNORE INTO policy_source (source_id, org_id, url, discovered_via, domain_match, "
                         "status, note) VALUES (?, ?, ?, 'manual', NULL, 'candidate', ?)",
                         (stable_id("src", org_id, row["url"]), org_id, row["url"], note))
            n += 1
    return n


def load_service_search(conn, path: Path):
    """서비스명 검색으로 찾은, 대상이 운영자로 적힌 방침·약관 페이지를 policy_source(discovered_via=search)로 적재한다."""
    if not path.exists():
        return 0
    from .legacy import ensure_org
    n = 0
    with conn:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            org = ensure_org(conn, r["org_name"], "service_search")
            note = f"service search: '{r.get('title') or ''}' operators={r.get('operators')} ({r.get('found_at')})"
            conn.execute("INSERT OR IGNORE INTO policy_source (source_id, org_id, url, discovered_via, domain_match, status, note) "
                         "VALUES (?, ?, ?, 'search', 0, 'candidate', ?)", (stable_id("src", org, r["url"]), org, r["url"], note))
            n += 1
    return n

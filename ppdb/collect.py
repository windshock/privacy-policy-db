"""방침 페이지 캡처(Playwright). 번들 하나 = data/captures/<capture_id>/.

커밋하는 파일: meta.json, text.txt, tables.json
git에서 빼는 파일: raw/capture.warc.gz, raw/dom.html, raw/screenshot.jpg (meta.json에 해시만 남긴다)

텍스트는 숨김 요소까지 포함한 DOM 순회 결과다. 표 셀은 탭, 행은 줄바꿈으로 이어 붙여 레거시 원문과
같은 모양을 유지한다. 차단·캡차·로그인 요구는 우회하지 않고 실패로 기록한다.
"""
import gzip
import hashlib
import io
import json
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from . import VERSION
from .rawtext import classify, effective_date
from .util import ROOT, rel, sha256_bytes, stable_id

COLLECTOR_VERSION = f"ppdb-collect/{VERSION}"
CAPTURES = ROOT / "data/captures"
BODY_TYPES = {"document", "xhr", "fetch"}
MAX_BODY = 5_000_000

# 숨김 여부와 관계없이 DOM 텍스트를 모은다. 표는 rowspan/colspan을 펼친 격자로도 돌려준다.
EXTRACT_JS = r"""
() => {
  const SKIP = new Set(['SCRIPT','STYLE','NOSCRIPT','TEMPLATE','SVG','CANVAS','IFRAME','OBJECT']);
  const BLOCK = new Set(['ADDRESS','ARTICLE','ASIDE','BLOCKQUOTE','BR','CAPTION','DD','DETAILS','DIV','DL','DT',
    'FIELDSET','FIGCAPTION','FIGURE','FOOTER','FORM','H1','H2','H3','H4','H5','H6','HEADER','HR','LI','MAIN','NAV',
    'OL','OPTION','P','PRE','SECTION','SELECT','SUMMARY','TABLE','TBODY','TFOOT','THEAD','TR','UL']);
  const parts = [];
  const walk = (n) => {
    if (n.nodeType === 3) { parts.push(n.nodeValue); return; }
    if (n.nodeType !== 1 || SKIP.has(n.tagName)) return;
    const tag = n.tagName;
    if (BLOCK.has(tag)) parts.push('\n');
    if (tag === 'IMG' && n.alt) parts.push(' ' + n.alt + ' ');
    for (const c of n.childNodes) walk(c);
    if (n.shadowRoot) for (const c of n.shadowRoot.childNodes) walk(c);
    if (tag === 'TD' || tag === 'TH') parts.push('\t');
    if (BLOCK.has(tag)) parts.push('\n');
  };
  if (document.body) walk(document.body);
  const cellText = (c) => {
    const p = []; const w = (n) => { if (n.nodeType === 3) p.push(n.nodeValue);
      else if (n.nodeType === 1 && !SKIP.has(n.tagName)) { if (BLOCK.has(n.tagName)) p.push(' '); for (const k of n.childNodes) w(k); } };
    w(c); return p.join('').replace(/\s+/g, ' ').trim();
  };
  const tables = [...document.querySelectorAll('table')].map((t, index) => {
    const grid = [];
    [...t.rows].forEach((row, r) => {
      grid[r] = grid[r] || [];
      let c = 0;
      for (const cell of row.cells) {
        while (grid[r][c] !== undefined) c++;
        const text = cellText(cell);
        // HTML 상한: rowspan 65534(0이면 표 끝까지), colspan 1000
        const left = t.rows.length - r;
        const rs = cell.rowSpan === 0 ? left : Math.max(1, Math.min(cell.rowSpan || 1, 65534, left));
        const cs = Math.max(1, Math.min(cell.colSpan || 1, 1000));
        for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) {
          grid[r + i] = grid[r + i] || [];
          grid[r + i][c + j] = text;
        }
        c += cs;
      }
    });
    const header = [...t.rows].findIndex(row => [...row.cells].some(c => c.tagName === 'TH'));
    return {index, caption: t.caption ? cellText(t.caption) : null,
            header_row: header, rows: grid.map(r => [...r].map(v => v === undefined ? '' : v))};
  });
  return {title: document.title, text: parts.join(''), tables};
}
"""


def normalize_text(raw: str) -> str:
    lines = []
    for line in raw.replace("\r", "").split("\n"):
        cells = [" ".join(c.split()) for c in line.split("\t")]
        while cells and not cells[-1]:
            cells.pop()
        line = "\t".join(cells).strip(" ")
        if line or (lines and lines[-1]):
            lines.append(line)
    return "\n".join(lines).strip() + "\n"


class WarcWriter:
    """WARC/1.1 최소 구현. 레코드마다 gzip 멤버 하나."""

    def __init__(self):
        self.buf = io.BytesIO()

    def record(self, rtype, uri, block: bytes, content_type, date=None, extra=None):
        headers = {
            "WARC-Type": rtype, "WARC-Record-ID": f"<urn:uuid:{uuid.uuid4()}>",
            "WARC-Date": date or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "Content-Type": content_type, "Content-Length": str(len(block)),
            "WARC-Block-Digest": "sha256:" + hashlib.sha256(block).hexdigest(),
        }
        if uri:
            headers["WARC-Target-URI"] = uri
        headers.update(extra or {})
        head = "WARC/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in headers.items()) + "\r\n"
        with gzip.GzipFile(fileobj=self.buf, mode="ab", mtime=0) as gz:
            gz.write(head.encode("utf-8") + block + b"\r\n\r\n")

    def response(self, uri, status, reason, headers, body, date=None):
        head = f"HTTP/1.1 {status} {reason or ''}\r\n" + "".join(
            f"{k}: {v}\r\n" for k, v in headers.items() if k.lower() not in ("content-encoding", "transfer-encoding"))
        self.record("response", uri, head.encode("utf-8", "replace") + b"\r\n" + body,
                    "application/http;msgtype=response", date)

    def getvalue(self):
        return self.buf.getvalue()


def _write(path: Path, data: bytes, committed: bool, files: dict, bundle: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    files[path.relative_to(bundle).as_posix()] = {"sha256": sha256_bytes(data), "bytes": len(data), "committed": committed}


class Collector:
    def __init__(self, out_dir: Path = CAPTURES, min_interval=1.0, nav_timeout=30000, screenshot=True, isolated=True,
                 hard_limit=180):
        self.out_dir, self.min_interval, self.nav_timeout, self.screenshot = out_dir, min_interval, nav_timeout, screenshot
        self.isolated, self.hard_limit = isolated, hard_limit
        self._last = {}
        self._pw = self._browser = None

    def __enter__(self):
        if self.isolated:
            return self
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        probe = self._browser.new_context()
        self.user_agent = f"{probe.new_page().evaluate('navigator.userAgent')} {COLLECTOR_VERSION}"
        probe.close()
        return self

    def __exit__(self, *exc):
        if self.isolated:
            return
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()

    def _pace(self, url):
        host = urlsplit(url).hostname or ""
        wait = self._last.get(host, 0) + self.min_interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last[host] = time.monotonic()

    def capture_pdf(self, org_id, url, source_id, url_basis, meta, bundle, files, context):
        """PDF 방침: 원본을 raw/document.pdf로 두고 pdftotext -layout으로 텍스트를 만든다(poppler 필요)."""
        import shutil
        import subprocess
        import tempfile
        resp = context.request.get(url, timeout=self.nav_timeout)
        meta.update(final_url=resp.url, http_status=resp.status, title=None, frames=[], kind="pdf")
        if resp.status >= 400:
            meta.update(status="failed", failure_reason=f"HTTP {resp.status}")
            return
        body = resp.body()
        _write(bundle / "raw/document.pdf", body, False, files, bundle)
        if not shutil.which("pdftotext"):
            meta.update(status="failed", failure_reason="pdftotext 없음(poppler 필요)")
            return
        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            tmp.write(body)
            tmp.flush()
            out = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", tmp.name, "-"], capture_output=True, timeout=60)
        # -layout은 열을 공백으로 맞춘다. 공백 2칸 이상을 탭으로 바꿔 표처럼 읽을 수 있게 한다(text-v1).
        raw_text = out.stdout.decode("utf-8", "replace").replace("\f", "\n")
        text = normalize_text("\n".join(re.sub(r" {2,}", "\t", line.strip()) for line in raw_text.split("\n")))
        meta["status"] = "ok" if text.strip() else "failed"
        if not text.strip():
            meta["failure_reason"] = "PDF에서 텍스트를 뽑지 못함(이미지 PDF일 수 있음)"
        data = text.encode("utf-8")
        quality, basis = classify(text)
        meta.update(text_sha256=sha256_bytes(data), doc_quality=quality, quality_basis=basis, tables=0,
                    pdf_converter=subprocess.run(["pdftotext", "-v"], capture_output=True).stderr.decode().splitlines()[0])
        _write(bundle / "text.txt", data, True, files, bundle)
        _write(bundle / "tables.json", b"[]\n", True, files, bundle)

    def capture(self, org_id: str, url: str, source_id: str = None, url_basis: str = "discovered", archive=None):
        """격리 모드(기본)에서는 캡처마다 작업 프로세스를 띄우고, 제한 시간을 넘기면 프로세스째 끊고 실패로 기록한다."""
        if not self.isolated:
            return self._capture(org_id, url, source_id, url_basis, archive)
        from .worker import run_isolated
        self._pace(archive["url"] if archive else url)
        job = {"org_id": org_id, "url": url, "source_id": source_id, "url_basis": url_basis, "archive": archive,
               "out_dir": str(self.out_dir), "screenshot": self.screenshot}
        ok, result = run_isolated(["capture", json.dumps(job, ensure_ascii=False)], self.hard_limit)
        if ok:
            return result
        collected_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        method = "wayback" if archive else "playwright"
        capture_id = stable_id("cap", method, org_id, url, collected_at)
        bundle = self.out_dir / capture_id
        bundle.mkdir(parents=True, exist_ok=True)
        meta = {"capture_id": capture_id, "org_id": org_id, "source_id": source_id, "requested_url": url,
                "url_basis": url_basis, "collected_at": collected_at, "collector_version": COLLECTOR_VERSION,
                "method": method, "status": "failed", "failure_reason": result, "files": {}}
        (bundle / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return meta

    def _capture(self, org_id: str, url: str, source_id: str = None, url_basis: str = "discovered", archive=None):
        """archive: {"url": 보관본 주소, "timestamp": YYYYMMDDhhmmss}이면 보관본을 열고 url은 원래 주소로 기록한다."""
        nav_url = archive["url"] if archive else url
        self._pace(nav_url)
        if archive:
            ts = archive["timestamp"]
            collected_at = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}T{ts[8:10]}:{ts[10:12]}:{ts[12:14]}+00:00"
        else:
            collected_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        method = "wayback" if archive else "playwright"
        capture_id = stable_id("cap", method, org_id, url, collected_at)
        bundle = self.out_dir / capture_id
        files, meta = {}, {
            "capture_id": capture_id, "org_id": org_id, "source_id": source_id, "requested_url": url,
            "url_basis": url_basis, "collected_at": collected_at, "collector_version": COLLECTOR_VERSION,
            "browser": self._browser.version, "method": method, "warc_scope": sorted(BODY_TYPES | {"pdf"}),
        }
        if archive:
            meta.update(archive_url=nav_url, collected_at_basis="Wayback Machine 보관 시각(UTC)",
                        fetched_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        context = self._browser.new_context(locale="ko-KR", viewport={"width": 1280, "height": 900},
                                            user_agent=self.user_agent)
        meta["user_agent"] = self.user_agent
        if urlsplit(url).path.lower().endswith(".pdf"):
            try:
                self.capture_pdf(org_id, url, source_id, url_basis, meta, bundle, files, context)
            except Exception as exc:
                meta.update(status="failed", failure_reason=f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}")
            context.close()
            meta["files"] = files
            bundle.mkdir(parents=True, exist_ok=True)
            (bundle / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return meta
        page = context.new_page()
        page.set_default_timeout(20000)  # content()·evaluate() 등이 무한정 기다리지 않게 한다
        responses = []
        page.on("response", lambda r: responses.append((r, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))))
        try:
            main = page.goto(nav_url, wait_until="domcontentloaded", timeout=self.nav_timeout)
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                meta["networkidle"] = False
            status = main.status if main else None
            meta.update(final_url=page.url, http_status=status)
            frames = []
            for i, frame in enumerate(page.frames):
                try:
                    data = frame.evaluate(EXTRACT_JS) or {}  # 이동 중인 frame은 None을 돌려줄 수 있다
                    if "text" not in data:
                        raise ValueError("frame 내용 없음")
                except Exception as exc:  # 분리된 frame 등
                    frames.append({"index": i, "url": frame.url, "error": str(exc)[:200]})
                    continue
                frames.append({"index": i, "url": frame.url, **data})
            text_parts, tables = [], []
            for fr in frames:
                if "text" not in fr:
                    continue
                body = normalize_text(fr["text"])
                if fr["index"] > 0:
                    if not body.strip():
                        continue
                    body = f"[frame {fr['index']}: {fr['url']}]\n{body}"
                text_parts.append(body)
                tables += [{"frame": fr["index"], **t} for t in fr["tables"]]
            text = "\n".join(text_parts)
            meta["title"] = frames[0].get("title") if frames else None
            meta["frames"] = [{"index": f["index"], "url": f["url"], **({"error": f["error"]} if "error" in f else {})}
                              for f in frames]
            if status is None or (status >= 400 and classify(text)[0] != "policy"):
                meta.update(status="failed", failure_reason=f"HTTP {status}")
            elif status >= 400:  # 서버가 오류 코드를 주면서도 방침 본문을 보내는 경우(예: 406)
                meta.update(status="ok", http_status_note=f"HTTP {status}이지만 본문이 방침으로 판정됨")
            elif not text.strip():
                meta.update(status="failed", failure_reason="빈 본문")
            else:
                meta["status"] = "ok"
            text_bytes = text.encode("utf-8")
            meta["text_sha256"] = sha256_bytes(text_bytes)
            quality, basis = classify(text)
            meta.update(doc_quality=quality, quality_basis=basis, tables=len(tables))
            _write(bundle / "text.txt", text_bytes, True, files, bundle)
            _write(bundle / "tables.json", (json.dumps(tables, ensure_ascii=False, indent=1) + "\n").encode("utf-8"),
                   True, files, bundle)
            dom = "".join(f"<!-- ppdb frame {i}: {f.url} -->\n{f.content()}\n" for i, f in enumerate(page.frames)
                          if not f.is_detached())
            _write(bundle / "raw/dom.html", dom.encode("utf-8"), False, files, bundle)
            if self.screenshot:
                _write(bundle / "raw/screenshot.jpg", page.screenshot(type="jpeg", quality=50), False, files, bundle)
        except Exception as exc:
            meta.update(status="failed", failure_reason=f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}")
        warc = WarcWriter()
        warc.record("warcinfo", None, json.dumps({"software": COLLECTOR_VERSION, "browser": meta["browser"],
                                                  "capture_id": capture_id}).encode(), "application/json")
        recorded = 0
        for resp, date in responses:
            rtype = resp.request.resource_type
            ctype = resp.headers.get("content-type", "")
            if rtype not in BODY_TYPES and "pdf" not in ctype:
                continue
            try:
                if resp.request.timing.get("responseEnd", -1) < 0:
                    continue  # 끝나지 않은 응답(롱폴링·스트리밍)은 본문을 기다리지 않는다
                body = resp.body()[:MAX_BODY]
            except Exception:
                continue  # 리디렉트 응답 등 본문 없음
            warc.response(resp.url, resp.status, resp.status_text, resp.headers, body, date)
            recorded += 1
        meta["warc_responses"] = recorded
        _write(bundle / "raw/capture.warc.gz", warc.getvalue(), False, files, bundle)
        context.close()
        meta["files"] = files
        (bundle / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return meta


def load_bundles(conn, captures_dir: Path = CAPTURES, root: Path = ROOT):
    """커밋된 번들(meta.json, text.txt)을 capture/document/capture_artifact로 적재한다."""
    if not captures_dir.exists():
        return 0
    n = 0
    with conn:
        for meta_path in sorted(captures_dir.glob("*/meta.json")):
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            bundle = meta_path.parent
            text_path = bundle_file(captures_dir, meta, "text.txt")
            sha, effective, effective_basis = None, None, "not_extracted"
            if (meta.get("status") == "failed" and str(meta.get("failure_reason", "")).startswith("HTTP 4")
                    and meta.get("doc_quality") == "policy" and text_path.exists()):
                # 예전 번들: 오류 코드와 함께 방침 본문이 온 경우를 성공으로 본다(수집기와 같은 규칙)
                meta["status"] = "ok"
                meta["http_status_note"] = f"{meta.pop('failure_reason')}이지만 본문이 방침으로 판정됨"
            if meta.get("status") == "ok" and text_path.exists():
                data = text_path.read_bytes()
                effective, basis = effective_date(data.decode("utf-8"), meta["collected_at"])
                effective_basis = basis or "no_date_phrase"
                sha = sha256_bytes(data)
                if sha != meta.get("text_sha256"):
                    raise ValueError(f"{text_path}: 해시가 meta.json과 다르다")
                conn.execute("INSERT OR IGNORE INTO document (sha256, raw_path, bytes, doc_quality, quality_basis) "
                             "VALUES (?, ?, ?, ?, ?)",
                             (sha, rel(text_path, root), len(data), meta["doc_quality"], meta["quality_basis"]))
            # 수집 당시의 org_id를 현재 별칭 사전으로 다시 정규화한다(별칭이 나중에 추가돼도 합쳐지게).
            from .names import canonical_name
            canon = canonical_name(meta["org_id"][4:]) or meta["org_id"][4:]
            meta["org_id"] = f"org:{canon}"
            conn.execute("INSERT OR IGNORE INTO organization (org_id, canonical_name) VALUES (?, ?)", (meta["org_id"], canon))
            conn.execute(
                "INSERT OR IGNORE INTO capture (capture_id, sha256, org_id, method, collector_version, status, "
                "failure_reason, source_url, url_basis, final_url, http_status, collected_at, collected_at_kind, "
                "collected_at_basis, effective_at, effective_at_basis, bundle_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, "
                "?, ?, ?, ?, 'exact', ?, ?, ?, ?)",
                (meta["capture_id"], sha, meta["org_id"], meta.get("method", "playwright"), meta["collector_version"],
                 "ok" if sha else "failed", meta.get("failure_reason") if not sha else None,
                 meta["requested_url"], meta.get("url_basis", "discovered"), meta.get("final_url"), meta.get("http_status"),
                 meta["collected_at"], meta.get("collected_at_basis", "collector clock (UTC)"), effective, effective_basis,
                 rel(bundle, root)))
            kinds = {"text.txt": "text", "tables.json": "tables_json", "raw/dom.html": "dom_html", "raw/document.pdf": "pdf",
                     "raw/screenshot.jpg": "screenshot", "raw/capture.warc.gz": "warc", "raw/action_log.txt": "action_log"}
            for name, info in meta.get("files", {}).items():
                if name in kinds:
                    conn.execute("INSERT OR IGNORE INTO capture_artifact (capture_id, kind, sha256, path) VALUES (?, ?, ?, ?)",
                                 (meta["capture_id"], kinds[name], info["sha256"], rel(bundle_file(captures_dir, meta, name), root)))
            n += 1
    return n


FRAME_MARK = re.compile(r"<!-- ppdb frame (\d+): (.*?) -->\n")


def retable(captures_dir: Path = CAPTURES, reason: str = "", only=None):
    """raw/dom.html에서 tables.json을 다시 만든다(페이지 스크립트 끔). text.txt와 문서 해시는 바꾸지 않는다.
    표 추출 JS를 고쳤을 때 다시 수집하지 않고 기존 번들을 고치는 용도다. 바뀐 번들 수를 돌려준다."""
    from playwright.sync_api import sync_playwright
    changed = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(java_script_enabled=False)
        for meta_path in sorted(captures_dir.glob("*/meta.json")):
            bundle = meta_path.parent
            if only and bundle.name not in only:
                continue
            dom_path, tables_path = bundle / "raw/dom.html", bundle / "tables.json"
            if not dom_path.exists() or not tables_path.exists():
                continue
            dom = dom_path.read_text(encoding="utf-8")
            marks = list(FRAME_MARK.finditer(dom))
            tables = []
            for i, m in enumerate(marks):
                html = dom[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(dom)]
                page = context.new_page()
                try:
                    page.set_content(html, wait_until="domcontentloaded", timeout=30000)
                    tables += [{"frame": int(m.group(1)), **t} for t in page.evaluate(EXTRACT_JS)["tables"]]
                except Exception:
                    pass  # 깨진 frame은 건너뛴다
                finally:
                    page.close()
            data = (json.dumps(tables, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
            if data == tables_path.read_bytes():
                continue
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            tables_path.write_bytes(data)
            meta["files"]["tables.json"] = {"sha256": sha256_bytes(data), "bytes": len(data), "committed": True}
            meta["tables"] = len(tables)
            meta.setdefault("tables_regenerated", []).append({
                "from": "raw/dom.html", "dom_sha256": meta["files"].get("raw/dom.html", {}).get("sha256"),
                "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "collector_version": COLLECTOR_VERSION,
                "reason": reason})
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            changed += 1
        browser.close()
    return changed


def bundle_from_snapshot(out_dir: Path, org_id: str, url: str, data: dict, method: str, collector_version: str,
                         action_log: str):
    """다른 브라우저(예: Ego Lite)에서 뽑은 페이지 스냅샷으로 번들을 만든다.

    data: {"collected_at", "final_url", "http_status", "title", "text", "tables", "html", "error"}
    WARC는 없다(응답을 가로채지 않음). 실행한 스크립트를 action_log로 남긴다.
    """
    collected_at = data.get("collected_at") or datetime.now(timezone.utc).isoformat(timespec="seconds")
    capture_id = stable_id("cap", method, org_id, url, collected_at)
    bundle = out_dir / capture_id
    files = {}
    meta = {"capture_id": capture_id, "org_id": org_id, "source_id": None, "requested_url": url, "url_basis": "discovered",
            "collected_at": collected_at, "collector_version": collector_version, "method": method,
            "final_url": data.get("final_url"), "http_status": data.get("http_status"), "title": data.get("title"),
            "warc_scope": [], "note": "외부 브라우저 스냅샷: 응답 원본(WARC)은 없고 DOM과 실행 스크립트만 있다"}
    text = normalize_text(data.get("text") or "")
    status = data.get("http_status")
    if data.get("error"):
        meta.update(status="failed", failure_reason=data["error"][:300])
    elif status and status >= 400:
        meta.update(status="failed", failure_reason=f"HTTP {status}")
    elif not text.strip():
        meta.update(status="failed", failure_reason="빈 본문")
    else:
        meta["status"] = "ok"
    text_bytes = text.encode("utf-8")
    quality, basis = classify(text)
    meta.update(text_sha256=sha256_bytes(text_bytes), doc_quality=quality, quality_basis=basis,
                tables=len(data.get("tables") or []))
    _write(bundle / "text.txt", text_bytes, True, files, bundle)
    tables = [{"frame": 0, **t} for t in (data.get("tables") or [])]
    _write(bundle / "tables.json", (json.dumps(tables, ensure_ascii=False, indent=1) + "\n").encode("utf-8"), True, files, bundle)
    if data.get("html"):
        _write(bundle / "raw/dom.html", data["html"].encode("utf-8"), False, files, bundle)
    _write(bundle / "raw/action_log.txt", action_log.encode("utf-8"), False, files, bundle)
    meta["files"] = files
    (bundle / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return meta


def dedupe_bundles(captures_dir: Path = CAPTURES):
    """같은 URL의 이전 번들과 text·tables가 바이트 단위로 같으면 새 번들에서 그 두 파일을 지우고 dedup_of를 남긴다.
    캡처 사건(수집 시각)은 meta.json으로 남고, 내용은 원본 번들을 가리킨다. 지운 번들 수를 돌려준다."""
    metas = []
    for meta_path in captures_dir.glob("*/meta.json"):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("status") == "ok":
            metas.append((meta.get("collected_at", ""), meta_path, meta))
    first = {}
    removed = 0
    for _, meta_path, meta in sorted(metas, key=lambda x: x[0]):
        files = meta.get("files", {})
        key = (meta.get("requested_url"), files.get("text.txt", {}).get("sha256"), files.get("tables.json", {}).get("sha256"))
        if meta.get("dedup_of"):
            # 이미 원본을 가리키는 번들에 파일이 되살아났으면(checkout·동기화) 다시 지운다.
            for name in ("text.txt", "tables.json"):
                path = meta_path.parent / name
                if path.exists():
                    path.unlink()
                    removed += 1
            continue
        if None in key[1:]:
            continue
        if key not in first:
            first[key] = meta["capture_id"]
            continue
        bundle = meta_path.parent
        for name in ("text.txt", "tables.json"):
            (bundle / name).unlink(missing_ok=True)
        meta["dedup_of"] = first[key]
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        removed += 1
    # 연결이 두 단계 이상이면(A→B→원본) 원본을 바로 가리키게 다시 쓴다.
    target = {m["capture_id"]: m.get("dedup_of") for _, _, m in metas}
    for _, meta_path, meta in metas:
        root = meta.get("dedup_of")
        seen = set()
        while root and target.get(root) and root not in seen:
            seen.add(root)
            root = target[root]
        if root and root != meta.get("dedup_of"):
            meta["dedup_of"] = root
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return removed


def bundle_file(captures_dir: Path, meta: dict, name: str) -> Path:
    """dedup_of를 따라가 실제 파일 경로를 돌려준다."""
    path = captures_dir / meta["capture_id"] / name
    seen = set()
    while not path.exists() and meta.get("dedup_of") and meta["dedup_of"] not in seen:
        seen.add(meta["dedup_of"])
        path = captures_dir / meta["dedup_of"] / name
        parent = captures_dir / meta["dedup_of"] / "meta.json"
        meta = json.loads(parent.read_text(encoding="utf-8")) if parent.exists() else {}
    return path

"""서비스에서 도메인·서버를 찾는다: 서비스 → 도메인 후보 → IP → 소유자.

공개 자료만 쓴다(방침 원문, Google Play, 인증서 투명성 로그 crt.sh, 공개 DNS(DoH), RIPEstat, RDAP).
능동 스캔은 하지 않는다. 원시 결과는 data/assets-private/(gitignore, 크기·재생성 가능)에 쓰고,
요약 그림은 scripts/overview/가 docs/overview/에 만든다.

판정은 후보다. 도메인 명의·IP 소유자는 운영 주체와 다를 수 있다(예: SKT 명의 서비스를 SK플래닛이 운영).
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .legacy import name_variants
from .names import canonical_name

UA = "ppdb-assets/1 (+https://github.com/windshock/privacy-policy-db)"
SECOND_LEVEL = {"co.kr", "or.kr", "ne.kr", "go.kr", "ac.kr", "re.kr", "pe.kr", "kr.co", "co.jp", "com.cn", "com.au", "co.uk"}
DOMAIN_RE = re.compile(r"(?<![\w@.-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:com|net|org|kr|biz|io|co|info|me|kr\.co))(?![\w-])",
                       re.I)
SKIP_DOMAINS = re.compile(r"(^|\.)(google\.com|gstatic\.com|googleapis\.com|w3\.org|apple\.com|youtube\.com|naver\.com|kakao\.com|"
                          r"daum\.net|privacy\.go\.kr|kisa\.or\.kr|ftc\.go\.kr|spo\.go\.kr|police\.go\.kr|ecrm\.police\.go\.kr|"
                          r"kopico\.go\.kr|cyberbureau\.police\.go\.kr|1336|schema\.org|facebook\.com|instagram\.com)$", re.I)


def registered_domain(host: str) -> str:
    labels = host.lower().strip(".").lstrip("*.").split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in SECOND_LEVEL:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


class Net:
    """재시도·속도 제한·캐시가 있는 GET. 캐시는 jsonl(같은 URL은 다시 묻지 않는다)."""

    def __init__(self, cache_path: Path | None, delay=0.3):
        """cache_path가 None이면 응답 본문을 캐시하지 않는다(큰 페이지는 호출자가 뽑은 값만 따로 저장)."""
        self.cache_path, self.delay, self.cache = cache_path, delay, {}
        if cache_path and cache_path.exists():
            for line in cache_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # 중단된 실행이 남긴 잘린 줄
                    self.cache[r["url"]] = r
        self._last = 0.0

    def get(self, url, as_json=True, retries=4, timeout=60):
        if url in self.cache and self.cache[url].get("ok"):
            body = self.cache[url]["body"]
            return json.loads(body) if as_json else body
        err = None
        for attempt in range(retries):
            wait = self.delay - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko"})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    body = resp.read().decode("utf-8", "replace")
                value = json.loads(body) if as_json else body
                self._store(url, True, body)
                return value
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ConnectionError) as exc:
                err = exc
                if isinstance(exc, urllib.error.HTTPError) and exc.code == 404 and "rdap" in url:
                    break
                time.sleep(2 * (attempt + 1))
        self._store(url, False, str(err)[:200])
        return None

    def _store(self, url, ok, body):
        if self.cache_path is None:
            return
        r = {"url": url, "ok": ok, "body": body if ok else None, "error": None if ok else body,
             "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.cache[url] = r
        with self.cache_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# 1. 서비스 목록 ------------------------------------------------------------------------------------------------

# 업무 문구에서 서비스어를 뽑는다: "컬러링 부가서비스 운영", "문자매니저 서비스 운영", "소리샘류, 컬러링류 등 서비스의 운영"
TASK_SERVICE_RES = [
    re.compile(r"([가-힣A-Za-z0-9][가-힣A-Za-z0-9 ]{1,14}?)\s*(?:부가\s*)?서비스\s*(?:의\s*)?(?:운영|제공|개발)"),
    re.compile(r"([가-힣A-Za-z0-9]{2,10})류"),
]
GENERIC_TERMS = {"고객", "시스템", "인프라", "가입", "이동전화", "부가", "통화", "서비스", "상품", "개인정보", "모바일", "운영", "관련",
                 "각종", "제반", "기타", "해당", "회사", "등", "및", "제휴사", "타사", "상기", "당사", "본", "이동전화 서비스", "통화 부가", "VAS", "SMS"}


def generic_service_column(svc: str) -> bool:
    """서비스 칸이 여러 서비스를 묶은 일반 표기인지(예: '이동전화, WCDMA, LPWA, 인터넷 …')."""
    return svc.count(",") >= 2 or bool(re.search(r"이동전화|WCDMA|LPWA", svc))


def task_service_terms(task: str):
    terms = []
    for rx in TASK_SERVICE_RES:
        for m in rx.finditer(task or ""):
            t = re.sub(r"\s+", " ", m.group(1)).strip()
            t = re.sub(r"^(이동전화|통화|모바일|각종|제반|및|등|상기)\s+", "", t)
            t = re.sub(r"(류)?\s*등$|류$|\s+관련$", "", t).strip()
            words = t.split()
            if len(words) > 3:
                t = " ".join(words[-2:])
            if len(t) >= 2 and t not in GENERIC_TERMS and not re.search(r"(VAS|SMS|\(|\))", t) and t not in terms:
                terms.append(t)
    return terms[:4]


def services(conn, subject: str, root: Path, as_of: str):
    """대상 회사가 걸린 주장(최신 버전)의 서비스와 사례 자산.
    [{service, counterparty, kinds, tasks, capture_ids, case_assets, name_source}]

    서비스 이름 출처(name_source): column(표의 서비스 칸) / task(서비스 칸이 없거나 묶음 표기일 때 업무 문구의 서비스어) /
    case(수동 조사 행) / case+policy(사례 행을 같은 회사의 서비스 칸 없는 방침 주장에 합침) / none(이름 없음).
    """
    from .query import latest_captures
    from .versions import attachment_parents
    subj = f"org:{canonical_name(subject)}"
    latest = latest_captures(conn, as_of)
    # 첨부(PDF·현황 페이지)는 최신 버전이 연결한 것만 현재로 본다. 옛 버전의 첨부 PDF는 계열이 달라 '최신'으로 잡힌다.
    parents = attachment_parents(root / "data/discovery/version_links.jsonl")
    stale = {r["capture_id"] for r in conn.execute("SELECT capture_id, source_url FROM capture")
             if r["source_url"] in parents and not (parents[r["source_url"]] & latest)}
    latest -= stale
    out = {}

    def entry(key, source):
        return out.setdefault(key, {"service": key[1], "counterparty": key[0][4:], "kinds": set(), "tasks": set(),
                                    "capture_ids": set(), "case_assets": [], "name_source": source})

    for r in conn.execute("SELECT c.claim_id, c.from_org_id, c.to_org_id, c.kind, c.task, c.purpose, c.origin_detail, c.capture_id "
                          "FROM claim c WHERE c.origin = 'extractor' AND (c.to_org_id = ? OR c.from_org_id = ?)", (subj, subj)):
        if r["capture_id"] not in latest:
            continue
        detail = json.loads(r["origin_detail"]) if (r["origin_detail"] or "").startswith("{") else {}
        other = r["from_org_id"] if r["to_org_id"] == subj else r["to_org_id"]
        if r["to_org_id"] != subj:
            continue  # 대상이 남에게 맡긴 관계는 대상의 서버가 아니다
        svc = (detail.get("service") or "").strip(" ,")
        if detail.get("service_carried") and len(svc) < 3:
            svc = ""
        task = r["task"] or r["purpose"] or ""
        names = [(svc, "column")] if svc and not generic_service_column(svc) else []
        if not names:
            names = [(t, "task") for t in task_service_terms(task)] or [(svc or "(서비스 열 없음)", "column" if svc else "none")]
        for name, source in names:
            e = entry((other, name), source)
            e["kinds"].add(r["kind"])
            e["tasks"].add(task[:80])
            e["capture_ids"].add(r["capture_id"])
    case_path = root / "case-studies" / "skplanet" / "case_claims.json"
    if case_path.exists() and canonical_name(subject) == "SK플래닛":
        for row in json.loads(case_path.read_text(encoding="utf-8"))["rows"]:
            for cp in row["counterparties"]:
                org = f"org:{canonical_name(cp)}"
                unnamed = (org, "(서비스 열 없음)")
                if unnamed in out:  # 같은 회사의 이름 없는 방침 주장에 사례 서비스명을 붙인다(행복충전 ← SK가스 방침)
                    e = out.pop(unnamed)
                    e["service"], e["name_source"] = row["service"], "case+policy"
                    out[(org, row["service"])] = e
                e = entry((org, row["service"]), "case")
                e["kinds"].add(row["kind"] or "후보")
                e["tasks"].add(row["relation"][:80])
                e["case_assets"] += row.get("assets", [])
    rows = []
    for e in out.values():
        rows.append({**e, "kinds": sorted(e["kinds"]), "tasks": sorted(e["tasks"])[:5], "capture_ids": sorted(e["capture_ids"])})
    return sorted(rows, key=lambda r: (r["counterparty"], r["service"]))


# 2. 도메인 후보 ------------------------------------------------------------------------------------------------

def text_domains(text: str, keys, window=6, near=None):
    """서비스명이 나온 줄 앞뒤 window줄에서 도메인·URL을 뽑는다.

    near(대상 회사 이름들)를 주면 같은 구간에 그 이름이 있을 때만 뽑는다. 서비스명 근처의 상담 창구·다른 수탁자 행에서
    도메인을 잘못 잡는 일을 막는다(예: SKT 방침의 비즈링 상담 창구 www.bizring.kr, 수탁자는 인크로스).
    """
    lines = text.split("\n")
    squeeze = lambda t: re.sub(r"\s+", "", t)
    names = [squeeze(n) for n in near or []]
    found = set()
    for i, line in enumerate(lines):
        if any(k and k in line for k in keys):
            block = lines[max(0, i - 1): i + window]
            if names and not any(n in squeeze("\n".join(block)) for n in names):
                continue
            for chunk in block:
                for m in DOMAIN_RE.finditer(chunk.lower()):
                    host = m.group(1).strip(".")
                    if not SKIP_DOMAINS.search(host) and "." in host and not re.fullmatch(r"[\d.]+", host):
                        found.add(host)
    return found


def service_keys(service: str):
    if service == "(서비스 열 없음)":
        return []
    keys = [k.strip() for k in re.split(r"[/,()]| - ", service) if len(k.strip()) >= 2]
    return [k for k in keys if not re.fullmatch(r"(서비스|이동전화|WCDMA|LPWA|모바일|후보)", k, re.I)][:4]


def play_lookup(net: Net, query: str, per=3):
    from .appstore import app_details, app_ids
    html = net.get(f"https://play.google.com/store/search?q={urllib.parse.quote(query)}&c=apps&hl=ko&gl=KR", as_json=False)
    out = []
    for app_id in app_ids(html or "")[:per]:
        url = f"https://play.google.com/store/apps/details?id={app_id}&hl=ko&gl=KR"
        det = app_details(net.get(url, as_json=False) or "", url)
        title = re.search(r"<title[^>]*>([^<]+)</title>", net.get(url, as_json=False) or "")
        out.append({"app_id": app_id, "title": title.group(1).replace(" - Google Play 앱", "").strip() if title else None, **det})
    return out


def ct_hosts(net: Net, query: str, org=False, limit=3000):
    """crt.sh로 인증서의 이름 목록. org=True면 발급 대상 조직명(O=)으로 찾는다."""
    param = "O" if org else "q"
    value = query if org else f"%.{query}"
    rows = net.get(f"https://crt.sh/?{param}={urllib.parse.quote(value)}&output=json", timeout=180) or []
    hosts = {}
    for r in rows[:20000]:
        # 조직명(O=) 검색에서는 name_value에 조직명이 오므로 common_name을 쓴다(SAN은 인증서별 조회가 필요해 생략).
        names = r.get("common_name") if org else r.get("name_value")
        for name in (names or "").split("\n"):
            name = name.strip().lower().lstrip("*.")
            if name and "." in name and " " not in name:
                h = hosts.setdefault(name, {"first": r.get("not_before"), "last": r.get("not_before"), "issuer": r.get("issuer_name")})
                h["first"] = min(h["first"] or "", r.get("not_before") or "") or h["first"]
                h["last"] = max(h["last"] or "", r.get("not_before") or "")
    return dict(list(hosts.items())[:limit])


# 3. DNS와 소유자 ------------------------------------------------------------------------------------------------

def resolve(net: Net, host: str):
    """공개 DNS(dns.google)로 CNAME 연결과 A 레코드."""
    d = net.get(f"https://dns.google/resolve?name={urllib.parse.quote(host)}&type=A") or {}
    cnames = [a["data"].rstrip(".") for a in d.get("Answer", []) if a.get("type") == 5]
    ips = [a["data"] for a in d.get("Answer", []) if a.get("type") == 1]
    return {"status": d.get("Status"), "cnames": cnames, "ips": ips}


def ip_owner(net: Net, ip: str):
    """RIPEstat(ASN·보유자)와 RDAP(망 이름·조직)."""
    po = (net.get(f"https://stat.ripe.net/data/prefix-overview/data.json?resource={ip}") or {}).get("data", {})
    asns = [f"AS{a['asn']} {a.get('holder', '')}".strip() for a in po.get("asns", [])]
    rd = net.get(f"https://rdap.apnic.net/ip/{ip}") or {}
    names = set()

    def walk(ents):
        for e in ents or []:
            for item in (e.get("vcardArray") or [None, []])[1]:
                if item[0] in ("fn", "org") and isinstance(item[3], str):
                    names.add(item[3])
            walk(e.get("entities"))
    walk(rd.get("entities"))
    remarks = " ".join(" ".join(r.get("description", [])) for r in rd.get("remarks", []) or [])
    return {"prefix": po.get("resource"), "asns": asns, "netname": rd.get("name"), "country": rd.get("country"),
            "rdap_names": sorted(names)[:8], "remarks": remarks[:200]}


OWNER_SKP = re.compile(r"sk\s*planet|skplanet|에스케이\s*플래닛|sk\s*플래닛", re.I)


CLOUD_RE = re.compile(r"amazon|cloudflare|akamai|google|fastly|microsoft|wix|ntruss|naver cloud|alibaba|vercel|github|"
                      r"xserver|gabia|team internet|hivelocity|railway|digitalocean|ovh|hetzner", re.I)
PRIVATE_RE = re.compile(r"^(10\.|172\.(1[6-9]|2\d|3[01])\.|192\.168\.|127\.|169\.254\.)")


def band24(ip: str) -> str:
    return ip.rsplit(".", 1)[0] + ".0/24"


def run(conn, root: Path, subject: str, out_dir: Path, as_of: str, play=True, ct_org_names=("SK Planet", "SK planet Co., Ltd.")):
    out_dir.mkdir(parents=True, exist_ok=True)
    net = Net(out_dir / "http-cache.jsonl")
    svcs = services(conn, subject, root, as_of)
    texts = {}
    hosts = defaultdict(lambda: {"sources": set(), "services": set()})

    def add(host, source, svc_label=None):
        host = host.lower().strip(".")
        if not host or SKIP_DOMAINS.search(host):
            return
        hosts[host]["sources"].add(source)
        if svc_label:
            hosts[host]["services"].add(svc_label)

    for s in svcs:
        label = f"{s['counterparty']} / {s['service']}"
        keys = service_keys(s["service"]) if s["service"] != "(서비스 열 없음)" else []
        s["domains"] = {}
        for a in s["case_assets"]:
            if a["type"] in ("domain", "web_url"):
                host = urllib.parse.urlsplit(a["value"] if "://" in a["value"] else "http://" + a["value"]).hostname
                if host:
                    add(host, "case_asset", label)
                    s["domains"][host] = "case_asset"
        for cid in s["capture_ids"]:
            if cid not in texts:
                r = conn.execute("SELECT d.raw_path FROM capture c JOIN document d ON d.sha256 = c.sha256 WHERE c.capture_id = ?",
                                 (cid,)).fetchone()
                p = root / r["raw_path"] if r else None
                texts[cid] = p.read_text(encoding="utf-8") if p and p.exists() else ""
            for host in text_domains(texts[cid], keys, near=name_variants(subject)) if keys else ():
                add(host, "policy_text", label)
                s["domains"].setdefault(host, "policy_text")
        if play and keys:
            from .appstore import name_matches
            # 개발사가 상대 기관이나 대상과 맞는 앱만 쓴다(검색 상위에는 이름만 비슷한 남의 앱이 섞인다)
            apps = [a for a in play_lookup(net, keys[0])
                    if name_matches(s["counterparty"], a.get("developer")) or name_matches(subject, a.get("developer"))
                    or re.search(r"sk\s*telecom|에스케이텔레콤", a.get("developer") or "", re.I) and s["counterparty"] == "SK텔레콤"]
            s["apps"] = apps
            for app in apps:
                for field in ("website", "policy_url"):
                    host = urllib.parse.urlsplit(app.get(field) or "").hostname
                    if host:
                        add(host, f"play:{app['app_id']}", label)
                        s["domains"].setdefault(host, f"play:{app['app_id']}")
    # SK플래닛 명의로 발급된 인증서의 이름: 서비스와 무관하게 대상이 운영하는 호스트 후보(역방향)
    ct_org = {}
    for org in ct_org_names:
        ct_org.update(ct_hosts(net, org, org=True))
    for host in ct_org:
        add(host, "ct_org")
    # 서비스 전용 도메인은 인증서 로그로 하위 호스트를 넓힌다(큰 회사 대표 도메인은 수천 개라 건너뛴다)
    big = {registered_domain(h) for h, v in hosts.items() if v["sources"] == {"ct_org"}}
    reg_services = defaultdict(set)
    for h, v in list(hosts.items()):
        if v["sources"] & {"case_asset", "policy_text"}:
            reg_services[registered_domain(h)] |= v["services"]
    for reg in sorted(set(reg_services) - big):
        sub = ct_hosts(net, reg, limit=300)
        if len(sub) < 300:  # 300개 이상이면 큰 회사 도메인으로 보고 넓히지 않는다
            for host in sub:
                for svc in reg_services[reg] or [None]:
                    add(host, "ct_domain", svc)
    # DNS와 소유자
    owners = {}
    for host, h in hosts.items():
        h["dns"] = resolve(net, host)
        for ip in h["dns"]["ips"][:3]:
            if ip not in owners:
                owners[ip] = ip_owner(net, ip)
    for h in hosts.values():
        h["owners"] = [owners[ip] for ip in h["dns"]["ips"][:3] if ip in owners]
        blob = json.dumps(h["owners"], ensure_ascii=False)
        h["owner_is_subject"] = bool(OWNER_SKP.search(blob))
    result = {"subject": subject, "as_of": as_of, "services": svcs,
              "hosts": {k: {**v, "sources": sorted(v["sources"]), "services": sorted(v["services"]),
                            "ct_org": ct_org.get(k)} for k, v in hosts.items()}}
    (out_dir / "assets.json").write_text(json.dumps(result, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
    (out_dir / "assets.md").write_text(render(result), encoding="utf-8")
    return result


def render(res) -> str:
    hosts = res["hosts"]
    esc = lambda v: str(v or "").replace("|", "/").replace("\n", " ")
    owner = lambda h: "; ".join(sorted({(o["asns"][0] if o["asns"] else "?") + (f" / {o['netname']}" if o.get("netname") else "")
                                        for o in h.get("owners", [])})) or ("응답 없음" if not h["dns"]["ips"] else "?")
    lines = [f"# {res['subject']} 서비스의 도메인·서버 후보 ({res['as_of']})", "",
             "공개 자료(방침 원문, Google Play, crt.sh, 공개 DNS, RIPEstat, RDAP)만 썼고 "
             "능동 스캔은 하지 않았다. 도메인 명의와 IP 소유자는 운영 주체와 다를 수 있다.", "",
             f"- 서비스 {len(res['services'])}개, 호스트 후보 {len(hosts)}개, 해석되는 호스트 {sum(bool(h['dns']['ips']) for h in hosts.values())}개",
             f"- IP 소유자에 대상 이름이 나오는 호스트 {sum(h['owner_is_subject'] for h in hosts.values())}개",
             ""]
    lines += ["## 서비스별", ""]
    for s in res["services"]:
        lines += [f"### {s['counterparty']} / {s['service']}", "",
                  f"- 관계: {', '.join(s['kinds'])}. 업무: {esc('; '.join(s['tasks'])[:200])}"]
        if s.get("apps"):
            lines.append("- Play 검색 상위 앱: " + "; ".join(f"{a.get('title') or a['app_id']} ({a.get('developer') or '?'})" for a in s["apps"]))
        rel = sorted(h for h, v in hosts.items() if f"{s['counterparty']} / {s['service']}" in v["services"])
        if rel:
            lines += ["", "| 호스트 | 출처 | IP | 소유자(ASN / 망 이름) | 대상 소유 |", "|---|---|---|---|---|"]
            for h in rel[:40]:
                v = hosts[h]
                lines.append(f"| {h} | {', '.join(v['sources'])} | {', '.join(v['dns']['ips'][:2]) or '-'} | {esc(owner(v))} | "
                             f"{'**예**' if v['owner_is_subject'] else ''} |")
        else:
            lines.append("- 도메인 후보 없음")
        lines.append("")
    lines += ["## 대상 명의 인증서의 호스트(역방향)", "",
              "SK플래닛 명의로 발급된 인증서의 이름을 등록 도메인별로 묶었다. 대상 브랜드가 아닌 도메인이 있으면 남의 서비스를 운영하는 서버 후보다.", "",
              "| 등록 도메인 | 호스트 수 | 해석됨 | IP 소유자가 대상 | 예시 |", "|---|---|---|---|---|"]
    by_reg = defaultdict(list)
    for h, v in hosts.items():
        if "ct_org" in v["sources"]:
            by_reg[registered_domain(h)].append(h)
    for reg, hs in sorted(by_reg.items(), key=lambda x: -len(x[1])):
        lines.append(f"| {reg} | {len(hs)} | {sum(bool(hosts[h]['dns']['ips']) for h in hs)} | "
                     f"{sum(hosts[h]['owner_is_subject'] for h in hs)} | {esc(', '.join(sorted(hs)[:3]))} |")
    return "\n".join(lines) + "\n"


# 4. 사업 맥락으로 이름 추측(와일드카드 인증서 뒤의 호스트) ------------------------------------------------------------

def guess_names(hints: dict):
    """[(이름, 사례 행, 기반 도메인)]. 대상 도메인에는 모든 사업 단어를, 상대 기관 도메인에는 그 행의 단어만 붙인다."""
    affixes = hints["affixes"]
    out = []

    def forms(token):
        yield token
        for a in affixes:
            yield f"{token}-{a}"
            yield f"{a}-{token}"
            yield f"{a}.{token}"
            yield f"{token}{a}"

    for row_id, row in hints["rows"].items():
        for token in row["tokens"]:
            for base in hints["subject_domains"]:
                out += [(f"{name}.{base}", row_id, base) for name in forms(token)]
        for base in row.get("partner_domains", []):
            names = set(affixes) | {n for t in row["tokens"] for n in forms(t)}
            out += [(f"{name}.{base}", row_id, base) for name in sorted(names)]
    seen, uniq = set(), []
    for name, row_id, base in out:
        if name not in seen:
            seen.add(name)
            uniq.append((name, row_id, base))
    return uniq


def guess(conn, root: Path, out_dir: Path, hints_path: Path, delay=0.15):
    """사업 단어로 만든 이름을 공개 DNS로 확인한다. 기반 도메인이 아무 이름이나 해석하면(와일드카드 DNS) 그 응답은 기준선으로 거른다.
    해석된 이름은 소유자와, 이미 아는 호스트(assets.json)와 같은 IP·/24인지로 맥락을 붙인다."""
    import random
    import string
    hints = json.loads(hints_path.read_text(encoding="utf-8"))
    net = Net(out_dir / "http-cache.jsonl", delay=delay)
    known = {}
    assets_json = out_dir / "assets.json"
    if assets_json.exists():
        for host, v in json.loads(assets_json.read_text(encoding="utf-8"))["hosts"].items():
            for ip in v["dns"]["ips"]:
                known.setdefault(ip, set()).add(host)
    names = guess_names(hints)
    bases = sorted({b for _, _, b in names})
    baseline = {}
    for base in bases:
        ips = set()
        for _ in range(2):
            label = "".join(random.choice(string.ascii_lowercase) for _ in range(12))
            ips |= set(resolve(net, f"{label}.{base}")["ips"])
        baseline[base] = ips
    found = []
    for name, row_id, base in names:
        d = resolve(net, name)
        if d["status"] != 0 or not (d["ips"] or d["cnames"]):
            continue
        wildcard = bool(baseline[base]) and set(d["ips"]) <= baseline[base]
        found.append({"host": name, "row": row_id, "base": base, "ips": d["ips"], "cnames": d["cnames"], "wildcard_dns": wildcard})
    owners = {}
    for f in found:
        if f["wildcard_dns"]:
            continue
        for ip in f["ips"][:2]:
            if ip not in owners:
                owners[ip] = ip_owner(net, ip)
        f["owners"] = [owners[ip] for ip in f["ips"][:2] if ip in owners]
        f["same_ip_as"] = sorted({h for ip in f["ips"] for h in known.get(ip, ()) if h != f["host"]})[:6]
        nets = {ip.rsplit(".", 1)[0] for ip in f["ips"]}
        f["same_24_as"] = sorted({h for ip, hs in known.items() if ip.rsplit(".", 1)[0] in nets for h in hs if h != f["host"]})[:6]
    result = {"tried": len(names), "bases": bases, "wildcard_bases": {b: sorted(v) for b, v in baseline.items() if v}, "found": found}
    (out_dir / "guess.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "guess.md").write_text(render_guess(result), encoding="utf-8")
    return result


def render_guess(res) -> str:
    esc = lambda v: str(v or "").replace("|", "/")
    real = [f for f in res["found"] if not f["wildcard_dns"]]
    lines = ["# 사업 맥락으로 추측한 호스트 이름", "",
             f"- 시도한 이름 {res['tried']}개, 기반 도메인 {len(res['bases'])}개. 공개 DNS(dns.google)만 물었고 서버에는 접속하지 않았다.",
             f"- 와일드카드 DNS인 기반 도메인: {', '.join(f'{b} → {v}' for b, v in res['wildcard_bases'].items()) or '없음'}",
             f"- 해석된 이름 {len(res['found'])}개 중 와일드카드 기준선이 아닌 것 {len(real)}개", "",
             "",
             "| 호스트 | 사례 행 | IP / CNAME | 소유자(ASN) | 같은 IP의 아는 호스트 | 같은 /24의 아는 호스트 |", "|---|---|---|---|---|---|"]
    for f in sorted(real, key=lambda f: (f["base"], f["host"])):
        owner = "; ".join(sorted({o["asns"][0] if o["asns"] else "?" for o in f.get("owners", [])}))
        lines.append(f"| {f['host']} | {f['row']} | {esc(', '.join(f['ips'][:2]) or ', '.join(f['cnames'][:1]))} | {esc(owner)} | "
                     f"{esc(', '.join(f['same_ip_as']))} | {esc(', '.join(f['same_24_as'][:3]))} |")
    return "\n".join(lines) + "\n"


# 5. 대상이 쓰는 IP 대역(/24)과 그 안의 호스트 -------------------------------------------------------------------------

SUBJECT_NAME_RE = re.compile(r"sk\s*planet|skplanet|에스케이\s*플래닛|sk\s*플래닛", re.I)


def whois_query(server: str, query: str, timeout=12):
    """43번 포트 WHOIS(IPv4). 클러스터에서는 막혀 있어 맥 등 열린 곳에서 돌린다."""
    import socket
    ip = socket.getaddrinfo(server, 43, socket.AF_INET)[0][4][0]
    with socket.create_connection((ip, 43), timeout=timeout) as sock:
        sock.sendall((query + "\r\n").encode())
        chunks = []
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data)
    return b"".join(chunks).decode("utf-8", "replace")


def domain_registrant(cache: dict, domain: str):
    """등록 도메인의 등록인. .kr은 KISA, .com/.net은 등록기관 WHOIS(가려져 있거나 응답이 없으면 None)."""
    if domain in cache:
        return cache[domain]
    value = None
    try:
        if domain.endswith(".kr"):
            m = re.search(r"^등록인\s*:\s*(.+)$", whois_query("whois.kr", domain), re.M)
            value = m.group(1).strip() if m else None
        elif domain.endswith((".com", ".net")):
            m = re.search(r"Registrar WHOIS Server:\s*(\S+)", whois_query("whois.verisign-grs.com", domain))
            if m:
                text = whois_query(m.group(1), domain, timeout=8)
                m2 = re.search(r"^Registrant (?:Organization|Name)\s*:\s*(.+)$", text, re.M | re.I)
                value = m2.group(1).strip() if m2 else None
    except OSError:
        value = None
    cache[domain] = value
    return value


def build_bands(hosts: dict, registrants: dict, since: str):
    """세 가지 공개 근거로 대상이 쓰는 /24를 만든다.

    - cert: 대상 명의(O=) 인증서, since 이후 갱신(분사·종료 사업의 옛 인증서 제외)
    - registrant: 도메인 등록인이 대상
    - ip_owner: IP 등록 정보(RDAP)에 대상 이름
    클라우드·CDN(남과 같이 씀)과 사설 IP는 빼고, ASN 단위는 통신사 전체라 쓰지 않는다.
    hosts: {host: {"ips": [...], "owners": [...], "sources": [...], "ct_org": {...}}}
    """
    bands = {}
    for h, v in hosts.items():
        seeds = []
        if "ct_org" in v.get("sources", ()) and ((v.get("ct_org") or {}).get("last") or "") >= since:
            seeds.append("cert")
        reg = registrants.get(registered_domain(h))
        if reg and SUBJECT_NAME_RE.search(reg):
            seeds.append("registrant")
        if SUBJECT_NAME_RE.search(json.dumps(v.get("owners", []), ensure_ascii=False)):
            seeds.append("ip_owner")
        if v.get("operator_subject"):
            seeds.append("operator")  # 그 호스트의 방침·약관 본문이 대상을 운영자로 적음
        v["seeds"] = seeds
        if not seeds:
            continue
        owners = v.get("owners") or []
        for i, ip in enumerate(v.get("ips", [])[:3]):
            o = owners[i] if i < len(owners) else {}
            if PRIVATE_RE.match(ip) or CLOUD_RE.search(json.dumps(o, ensure_ascii=False)):
                continue
            e = bands.setdefault(band24(ip), {"owner": (o.get("asns") or ["?"])[0], "seed_hosts": {}})
            e["seed_hosts"].setdefault(h, seeds)
    for v in hosts.values():
        v["band"] = next((band24(ip) for ip in v.get("ips", []) if band24(ip) in bands), None)
        v["private_ip"] = any(PRIVATE_RE.match(ip) for ip in v.get("ips", []))
    grade_hosts(hosts, bands)
    return bands


# 이름 형제 판정: 환경·역할 접사를 떼고 남은 핵심 이름
NAME_AFFIXES = {"stg", "stage", "staging", "dev", "devel", "test", "tst", "qa", "alpha", "beta", "prd", "prod", "live",
                "download", "dl", "api", "admin", "adm", "cdn", "static", "img", "image", "www", "m", "mobile", "web",
                "app", "origin", "new", "old", "bo", "fo", "op"}
GENERIC_CORES = {"www", "m", "api", "admin", "mail", "web", "app", "login", "auth", "home", "main", "service", "portal"}
CDN_NAME_RE = re.compile(r"akamai|edgesuite|edgekey|cloudfront|fastly|cdn|cloudflare|azureedge|googleusercontent", re.I)


def core_name(host: str):
    """(등록 도메인, 핵심 이름). 예: stg-nuguadmin.happyconnect.co.kr → (happyconnect.co.kr, nuguadmin)."""
    reg = registered_domain(host)
    label = host[: -len(reg)].rstrip(".") if host.endswith(reg) else host
    tokens = [t for t in re.split(r"[.\-_]", label.lower()) if t and t not in NAME_AFFIXES and not t.isdigit()]
    core = "".join(tokens)
    return reg, core


def weak_band(band: dict) -> bool:
    """근거 호스트가 하나이고 그 근거가 도메인 등록인뿐인 대역. 등록인은 도메인 단위 근거라,
    서버를 내리고 DNS 레코드만 남은 경우(예: creport.skplanet.co.kr)에도 대역을 연다."""
    seeds = band.get("seed_hosts", {})
    return len(seeds) == 1 and list(seeds.values())[0] == ["registrant"]


def grade_hosts(hosts: dict, bands: dict):
    """호스트마다 근거 등급을 붙인다(PLAN.md 네 번째 작업 묶음).

    A: 호스트 자체가 근거(대상 명의 인증서·도메인 등록인·IP 등록 정보)
    B: A와 같은 /24(클라우드·CDN 아님)
    C: 이름 형제 — 같은 등록 도메인, 접사를 뗀 핵심 이름이 같고(흔한 이름·4글자 미만 제외), 형제 중 하나가 A나 B
    note: 근거 대역 바로 옆 /24에만 있음(단독으로는 판정에 쓰지 않음)
    CDN 뒤 호스트는 IP로 판정하지 않는다(B를 주지 않음). 인접 /24는 형제 조건과 함께일 때만 C의 보조 근거로 적는다.
    """
    def neighbors(band):
        a, b, c = band.split(".")[:3]
        return {f"{a}.{b}.{int(c) + d}.0/24" for d in (-1, 1) if 0 <= int(c) + d <= 255}
    near = set().union(*(neighbors(b) for b in bands)) - set(bands) if bands else set()
    for v in hosts.values():
        owner_text = json.dumps(v.get("owners", []), ensure_ascii=False)
        v["cdn"] = bool(CDN_NAME_RE.search(" ".join(v.get("cnames", [])))) or bool(CLOUD_RE.search(owner_text))
        v["adjacent"] = next((band24(ip) for ip in v.get("ips", []) if band24(ip) in near), None)
        if v.get("seeds"):
            v["grade"], v["grade_reason"] = "A", "+".join(v["seeds"])
        elif v.get("band") and not v["cdn"] and weak_band(bands.get(v["band"], {})):
            # 근거가 도메인 등록인 호스트 1건뿐인 대역: 그 레코드가 서버를 내린 뒤 남은 것일 수 있어 B를 주지 않는다
            v["grade"], v["grade_reason"] = "note", f"{v['band']} (근거가 도메인 등록인 1건뿐인 대역)"
        elif v.get("band") and not v["cdn"]:
            v["grade"], v["grade_reason"] = "B", v["band"]
        else:
            v["grade"], v["grade_reason"] = None, ""
    strong = defaultdict(list)
    for h, v in hosts.items():
        if v["grade"] in ("A", "B"):
            strong[core_name(h)].append(h)
    for h, v in hosts.items():
        if v["grade"]:
            continue
        reg, core = core_name(h)
        sibs = [x for x in strong.get((reg, core), []) if x != h]
        if sibs and len(core) >= 4 and core not in GENERIC_CORES:
            extra = [r for r, ok in (("CDN 뒤, 원본 미확인", v["cdn"]), (f"인접 대역 {v['adjacent']}", v["adjacent"])) if ok]
            v["grade"], v["sibling_of"] = "C", sibs[0]
            v["grade_reason"] = f"이름 형제 {sibs[0]}" + (f" ({', '.join(extra)})" if extra else "")
        elif v["adjacent"] and not v["cdn"]:
            v["grade"], v["grade_reason"] = "note", f"인접 대역 {v['adjacent']}만"


def merge_apk_hosts(out_dir: Path, hosts: dict):
    """apk_hosts.json(클러스터 `ppdb assets-apk` 결과)의 호스트 중 공개 DNS에서 풀리는 것만 더한다.
    APK 문자열에는 클래스 이름 조각 같은 잡음이 많아 DNS 응답을 거름으로 쓴다. 조회 결과는 apk-dns.json에 둔다."""
    from .apk import SDK_DOMAINS, FALSE_HOSTS, plausible_host
    apath = out_dir / "apk_hosts.json"
    if not apath.exists():
        return
    A = json.loads(apath.read_text(encoding="utf-8"))
    tpath = out_dir / "app_targets.json"
    svc = {a["app_id"]: a.get("services", []) for a in json.loads(tpath.read_text(encoding="utf-8"))["apps"]} if tpath.exists() else {}
    dpath = out_dir / "apk-dns.json"
    dns = json.loads(dpath.read_text(encoding="utf-8")) if dpath.exists() else {}
    net = Net(None, delay=0.2)
    owners = {}
    for app_id, rec in A["apps"].items():
        for h in rec.get("hosts", {}):
            if SDK_DOMAINS.search(h) or SKIP_DOMAINS.search(h) or FALSE_HOSTS.search(h) or not plausible_host(h):
                continue
            if h not in dns:
                r = resolve(net, h)
                dns[h] = {"ips": r["ips"], "cnames": r["cnames"]}
                if r["ips"]:
                    dns[h]["owners"] = [owners.setdefault(ip, ip_owner(net, ip)) for ip in r["ips"][:2]]
                dpath.write_text(json.dumps(dns, ensure_ascii=False, indent=1), encoding="utf-8")
            if not dns[h]["ips"]:
                continue
            e = hosts.setdefault(h, {"ips": dns[h]["ips"], "cnames": dns[h]["cnames"], "owners": dns[h].get("owners", []),
                                     "sources": [], "ct_org": None, "services": []})
            e["sources"] = sorted(set(e["sources"]) | {f"apk:{app_id}"})
            e["services"] = sorted(set(e.get("services", [])) | set(svc.get(app_id, [])))


def bands_run(out_dir: Path, as_of: str, whois=True):
    """assets.json·guess.json을 합쳐 대역을 만들고 bands.json·bands.md를 쓴다. WHOIS는 whois-cache.json에 쌓는다."""
    A = json.loads((out_dir / "assets.json").read_text(encoding="utf-8"))
    gpath = out_dir / "guess.json"
    G = json.loads(gpath.read_text(encoding="utf-8")) if gpath.exists() else {"found": []}
    hosts = {}
    for h, v in A["hosts"].items():
        hosts[h] = {"ips": v["dns"]["ips"], "cnames": v["dns"].get("cnames", []), "owners": v.get("owners", []),
                    "sources": v["sources"], "ct_org": v.get("ct_org"), "services": v.get("services", [])}
    for f in G["found"]:
        if f["wildcard_dns"]:
            continue
        e = hosts.setdefault(f["host"], {"ips": f["ips"], "cnames": f.get("cnames", []), "owners": f.get("owners", []),
                                         "sources": [], "ct_org": None, "services": []})
        e["sources"] = sorted(set(e["sources"]) | {"guess"})
        e.setdefault("rows", []).append(f["row"])
    spath = out_dir / "search.json"
    if spath.exists():
        for h, v in json.loads(spath.read_text(encoding="utf-8"))["hosts"].items():
            e = hosts.setdefault(h, {"ips": v["dns"]["ips"], "cnames": v["dns"].get("cnames", []), "owners": v.get("owners", []),
                                     "sources": [], "ct_org": None, "services": []})
            e["sources"] = sorted(set(e["sources"]) | {"search"})
            e["services"] = sorted(set(e.get("services", [])) | set(v["services"]))
            e["operator_subject"] = e.get("operator_subject") or v["operator_subject"]
            if not e.get("owners") and v.get("owners"):
                e["owners"] = v["owners"]
    merge_apk_hosts(out_dir, hosts)
    cache_path = out_dir / "whois-cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    if whois:
        for d in sorted({registered_domain(h) for h in hosts}):
            domain_registrant(cache, d)
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    since = f"{int(as_of[:4]) - 2}{as_of[4:]}"
    bands = build_bands(hosts, cache, since)
    result = {"as_of": as_of, "since": since, "bands": bands, "hosts": hosts,
              "subject_registered_domains": sorted(d for d, r in cache.items() if r and SUBJECT_NAME_RE.search(r))}
    (out_dir / "bands.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "bands.md").write_text(render_bands(result), encoding="utf-8")
    return result


def render_bands(res) -> str:
    hosts, bands = res["hosts"], res["bands"]
    esc = lambda v: str(v or "").replace("|", "/")
    seed_n = {k: sum(k in v["seeds"] for v in hosts.values()) for k in ("cert", "registrant", "ip_owner", "operator")}
    by = {g: sorted(h for h, v in hosts.items() if v.get("grade") == g) for g in ("A", "B", "C", "note")}
    lines = [f"# 대상이 쓰는 IP 대역과 근거 등급 ({res['as_of']})", "",
             "세 가지 공개 근거(대상 명의 인증서 {since} 이후 갱신, 도메인 등록인, IP 등록 정보)로 대상이 쓰는 /24를 만들고, "
             "호스트마다 근거 등급을 붙였다. 클라우드·CDN과 사설 IP는 대역에서 뺐다.".format(since=res["since"]), "",
             "| 등급 | 뜻 | 수 |", "|---|---|---|",
             f"| A | 호스트 자체가 근거(인증서 {seed_n['cert']}, 등록인 {seed_n['registrant']}, IP 등록 정보 {seed_n['ip_owner']}, 방침상 운영자 {seed_n['operator']}) | {len(by['A'])} |",
             f"| B | A와 같은 /24(클라우드·CDN 아님) | {len(by['B'])} |",
             f"| C | 이름 형제(같은 등록 도메인·같은 핵심 이름, 형제가 A·B) | {len(by['C'])} |",
             f"| 참고 | 근거 대역 바로 옆 /24에만 있음(판정에 쓰지 않음) | {len(by['note'])} |", "",
             f"대상 등록 도메인 {len(res['subject_registered_domains'])}개, 대역 {len(bands)}개.", "",
             "## B·C 등급(근거가 아닌 호스트 중 대상이 운영할 가능성이 있는 것)", "",
             "| 등급 | 호스트 | 근거 | 찾은 경로 |", "|---|---|---|---|"]
    for g in ("B", "C"):
        for h in by[g]:
            lines.append(f"| {g} | {h} | {esc(hosts[h]['grade_reason'])} | {', '.join(hosts[h]['sources'])} |")
    lines += ["", "## 참고(인접 대역만)", ""]
    lines += [f"- {h}: {hosts[h]['grade_reason']}" for h in by["note"]] or ["- 없음"]
    lines += ["", "## 대역", "", "| 대역 | 소유(ASN) | 근거 호스트 수 | 예 |", "|---|---|---|---|"]
    for b, e in sorted(bands.items(), key=lambda x: -len(x[1]["seed_hosts"])):
        lines.append(f"| {b} | {esc(e['owner'])} | {len(e['seed_hosts'])} | {esc(', '.join(list(e['seed_hosts'])[:3]))} |")
    lines += ["", "## 대상이 등록인인 도메인", "", ", ".join(res["subject_registered_domains"]) or "없음",
              "", "## 공개 DNS에서 사설 IP로 해석되는 호스트", ""]
    lines += [f"- {h}: {', '.join(v['ips'][:2])}" for h, v in sorted(hosts.items()) if v["private_ip"]] or ["- 없음"]
    return "\n".join(lines) + "\n"


# 6. 서비스명 웹 검색으로 방침·약관 페이지를 찾아 운영자를 판정한다 ------------------------------------------------------

# 서비스명에서 떼어 낼 일반어(사례와 무관한 공통 규칙). "뮤직벨링" → "벨링", "V컬러링" → "컬러링"
GENERIC_SVC_WORDS = ["뮤직", "서비스", "스마트", "플러스", "프리미엄", "모바일", "온라인", "플랫폼", "시스템", "구독", "앱",
                     "T", "V", "SK", "에스케이", "통합", "신규", "기존"]
POLICY_BODY = re.compile(r"약관|처리\s*방침|개인정보\s*(수집|제공|처리)|이용\s*동의|귀중")
POLICY_HINT = re.compile(r"privacy|policy|약관|방침|terms|agree|정책|개인정보", re.I)
SEARCH_SUFFIXES = ("개인정보처리방침", "이용약관")
# 운영자 문형: "○○ 서비스는 … △△의 … 서비스", "△△(이하 '회사')", "개인정보처리자: △△"
OPERATOR_PATTERNS = [
    re.compile(r"서비스는[^.。\n]{0,80}?([가-힣A-Za-z0-9&·]{2,20})\s*(?:\(주\)|㈜|주식회사)?\s*의[^.。\n]{0,40}?서비스"),
    re.compile(r"([가-힣A-Za-z0-9&·]{2,20})\s*(?:\(주\)|㈜|주식회사)?\s*\(\s*이하\s*[\"'“‘「]?\s*회사"),
    re.compile(r"(?:개인정보\s*처리자|운영자|운영사|사업자명|회사명|상호)\s*[:：]\s*(?:주식회사|㈜)?\s*([가-힣A-Za-z0-9&·]{2,20})"),
    # 동의서·약관 문형: "<△△㈜ 귀중>", "△△㈜가 제공하는 콘텐츠", "△△㈜가 본인의 개인 정보를 수집"
    re.compile(r"<\s*(?:주식회사|㈜)?\s*([가-힣A-Za-z0-9&·]{2,20})\s*(?:\(주\)|㈜|주식회사)?\s*귀중\s*>"),
    re.compile(r"([가-힣A-Za-z0-9&·]{2,20})\s*(?:\(주\)|㈜|주식회사)?\s*(?:이|가)\s*(?:제공|운영)하는\s"),
    re.compile(r"([가-힣A-Za-z0-9&·]{2,20})\s*(?:\(주\)|㈜|주식회사)?\s*(?:이|가)\s*(?:본인|이용자|회원)의\s*개인\s*정보를\s*수집"),
]
NOT_COMPANY = re.compile(r"^(주식회사|회사|당사|본사|이용자|고객|서비스)$")


def query_variants(service: str, limit=3):
    """서비스명 → 검색어 핵심어들. 전체 이름, 일반어를 뗀 핵심어(앞·뒤 붙은 일반어 포함)."""
    base = re.sub(r"\(.*?\)", " ", service)
    out = []
    for part in re.split(r"[/,·]| - ", base):
        part = part.strip()
        if len(part) < 2:
            continue
        out.append(part)
        words = [w for w in part.split() if w not in GENERIC_SVC_WORDS]
        core = " ".join(words)
        for g in sorted(GENERIC_SVC_WORDS, key=len, reverse=True):
            if core.startswith(g) and len(core) - len(g) >= 2:
                core = core[len(g):].strip()
            if core.endswith(g) and len(core) - len(g) >= 2:
                core = core[: -len(g)].strip()
        if core and core != part and len(core) >= 2:
            out.append(core)
    seen, uniq = set(), []
    for q in out:
        if q not in seen and not re.fullmatch(r"[\d\s]+", q):
            seen.add(q)
            uniq.append(q)
    return uniq[:limit]


def page_text(net: Net, url: str):
    """정적 HTML 본문(스크립트 제외) 앞부분. 실패하면 None."""
    raw = net.get(url, as_json=False, retries=2, timeout=20)
    if not raw:
        return None
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    title = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", raw)
    import html as _html
    text = re.sub(r"\s+", " ", _html.unescape(text)).strip()
    return {"title": _html.unescape(title.group(1).strip())[:120] if title else "", "text": text[:20000]}


def policy_like(url: str, page) -> bool:
    """방침·약관·동의서로 보이는 페이지만 운영자 판정에 쓴다(기사 본문의 '○○이 운영하는' 문장 제외)."""
    if not page:
        return False
    head = page["text"][:3000]
    return bool(POLICY_HINT.search(url + " " + (page.get("title") or ""))) and bool(POLICY_BODY.search(head))


def operators(text: str):
    names = []
    for pat in OPERATOR_PATTERNS:
        for m in pat.finditer(text[:8000]):
            n = re.sub(r"\s+", " ", m.group(1)).strip(" .·")
            if 2 <= len(n) <= 30 and n not in names and not NOT_COMPANY.match(n):
                names.append(n)
    return names[:6]


SEARCH_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
SEARCH_SKIP = re.compile(r"(^|\.)(naver\.com|naver\.net|pstatic\.net|navercorp\.com|w3\.org|google\.com|gstatic\.com|youtube\.com|"
                         r"apple\.com|schema\.org|facebook\.com|instagram\.com|twitter\.com|x\.com)$", re.I)


def naver_search(query: str, limit=15, timeout=20):
    """네이버 웹 검색 결과 페이지에서 외부 링크를 순서대로 뽑는다. 한국어 서비스명 검색은 DuckDuckGo·Bing보다 정확했다
    (2026-12-15, '벨링 이용약관' → agree.mobile.nate.com)."""
    url = f"https://search.naver.com/search.naver?where=web&query={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers={"User-Agent": SEARCH_UA, "Accept-Language": "ko-KR,ko"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", "replace")
    out, seen = [], set()
    for m in re.finditer(r'href="(https?://[^"]+)"', body):
        u = m.group(1).replace("&amp;", "&")
        h = urllib.parse.urlsplit(u).hostname or ""
        if not h or SEARCH_SKIP.search(h) or u in seen:
            continue
        seen.add(u)
        out.append({"url": u, "title": ""})
        if len(out) >= limit:
            break
    return out


def service_search(conn, root: Path, subject: str, out_dir: Path, as_of: str, per_query=15, pause=2.5):
    """서비스마다 검색어 변형 × (방침, 약관)으로 검색하고, 방침·약관으로 보이는 결과를 받아 운영자를 판정한다.
    결과: search.json(호스트·운영자·DNS·IP 소유자), data/discovery/service_search.jsonl(운영자가 대상인 방침 = 수집 대상)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    net = Net(out_dir / "http-cache.jsonl", delay=0.5)
    cache_path = out_dir / "search-cache-naver.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    svcs = services(conn, subject, root, as_of)
    results = []
    if True:
        for s in svcs:
            if s["service"] == "(서비스 열 없음)":
                continue
            label = f"{s['counterparty']} / {s['service']}"
            for core in query_variants(s["service"]):
                for suf in SEARCH_SUFFIXES:
                    q = f"{core} {suf}"
                    if q not in cache:
                        try:
                            cache[q] = naver_search(q, limit=per_query)
                        except Exception as exc:  # 검색 제한 등은 기록만 하고 넘어간다
                            cache[q] = {"error": str(exc)[:120]}
                        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
                        time.sleep(pause)
                    for r in cache[q] if isinstance(cache[q], list) else []:
                        if r.get("url") and POLICY_HINT.search((r.get("url") or "") + " " + (r.get("title") or "")):
                            results.append({"service": label, "query": q, **r})
    # 운영자 문형 자체로 검색한다(서비스명을 몰라도 대상이 운영자인 약관·방침이 나온다). 대상 이름 표기 × 문형 틀.
    names = [n for n in name_variants(subject)] + [subject.replace("SK", "SK ")]
    templates = ["\"{n}㈜ 귀중\"", "\"{n}(주)의\" 서비스 약관", "{n} 이용약관", "{n} 개인정보처리방침", "\"{n}(이하 회사)\"",
                 "{n} 서비스 이용약관 동의", "{n} 콘텐츠 이용약관"]
    for n in dict.fromkeys(names):
        for t in templates:
            q = t.format(n=n)
            if q not in cache:
                try:
                    cache[q] = naver_search(q, limit=per_query)
                except Exception as exc:
                    cache[q] = {"error": str(exc)[:120]}
                cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
                time.sleep(pause)
            for r in cache[q] if isinstance(cache[q], list) else []:
                if r.get("url"):
                    results.append({"service": f"(운영자 문형 검색: {n})", "query": q, **r})
    pages = {}
    for r in results:
        u = r["url"]
        if u in pages:
            continue
        p = page_text(net, u)
        ops = operators(p["text"]) if policy_like(u, p) else []
        pages[u] = {"title": (p or {}).get("title"), "fetched": bool(p), "operators": ops, "policy_like": policy_like(u, p),
                    "operator_subject": any(SUBJECT_NAME_RE.search(o) for o in ops),
                    "names_subject": bool(p and SUBJECT_NAME_RE.search(p["text"][:8000]))}
    # 운영자가 대상인 페이지에서 같은 등록 도메인의 방침·약관 링크를 한 단계 따라간다(예: 서비스 방침 → 이용동의 약관 호스트)
    from .appstore import anchors
    for u, pg in list(pages.items()):
        if not pg["operator_subject"]:
            continue
        raw = net.get(u, as_json=False, retries=1, timeout=20) or ""
        reg = registered_domain(urllib.parse.urlsplit(u).hostname or "")
        svc = next((r["service"] for r in results if r["url"] == u), "")
        for href, txt in anchors(raw, u)[:300]:
            href = href.split("#", 1)[0]  # 같은 페이지의 조각 주소(#...)는 하나로 본다
            hh = urllib.parse.urlsplit(href).hostname or ""
            if href in pages or not hh or registered_domain(hh) != reg or not POLICY_HINT.search(href + " " + txt):
                continue
            p2 = page_text(net, href)
            ops = operators(p2["text"]) if policy_like(href, p2) else []
            pages[href] = {"title": (p2 or {}).get("title"), "fetched": bool(p2), "operators": ops,
                           "operator_subject": any(SUBJECT_NAME_RE.search(o) for o in ops),
                           "names_subject": bool(p2 and SUBJECT_NAME_RE.search(p2["text"][:8000])), "via": u}
            results.append({"service": svc, "query": f"link from {u}", "url": href, "title": txt[:80]})
    hosts = {}
    for r in results:
        h = urllib.parse.urlsplit(r["url"]).hostname
        if not h or SKIP_DOMAINS.search(h):
            continue
        pg = pages[r["url"]]
        e = hosts.setdefault(h, {"services": set(), "urls": set(), "operator_subject": False, "operators": set(),
                                 "names_subject": False})
        e["services"].add(r["service"])
        e["urls"].add(r["url"])
        e["operator_subject"] |= pg["operator_subject"]
        e["names_subject"] |= pg["names_subject"]
        e["operators"] |= set(pg["operators"])
    for h, e in hosts.items():
        d = resolve(net, h)
        e["dns"] = d
        e["owners"] = [ip_owner(net, ip) for ip in d["ips"][:2]] if e["operator_subject"] or e["names_subject"] else []
    res = {"as_of": as_of, "queries": len(cache), "results": len(results), "pages": pages,
           "hosts": {h: {**e, "services": sorted(e["services"]), "urls": sorted(e["urls"]), "operators": sorted(e["operators"])}
                     for h, e in hosts.items()}}
    (out_dir / "search.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    seeds = root / "data/discovery/service_search.jsonl"
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    known = set()
    if seeds.exists():
        known = {json.loads(l)["url"] for l in seeds.read_text(encoding="utf-8").splitlines() if l.strip()}
    with seeds.open("a", encoding="utf-8") as f:
        for u, pg in pages.items():
            if pg["operator_subject"] and u.split("#", 1)[0] not in known and "#" not in u:
                f.write(json.dumps({"org_name": subject, "url": u, "title": pg["title"], "operators": pg["operators"],
                                    "found_at": now}, ensure_ascii=False) + "\n")
    return res


# 7. 서비스 별칭 후보 ------------------------------------------------------------------------------------------------

def service_alias_candidates(svcs, search: dict):
    """같은 서비스로 보이는 서비스 노드 묶음 후보. 확정은 사람이 service_aliases.json에 적는다.

    근거: (1) 같은 운영자 페이지(검색 결과에서 운영자가 대상)에 여러 서비스 검색이 도달함
          (2) 한 서비스의 핵심어가 다른 서비스 이름에 들어 있음(예: 컬러링 ⊂ V 컬러링)
    """
    labels = [f"{s['counterparty']} / {s['service']}" for s in svcs
              if s["service"] != "(서비스 열 없음)" and not generic_service_column(s["service"])]
    alias_generic = GENERIC_TERMS | {"멤버십", "포인트", "결제", "쿠폰", "기부", "광고", "인증", "보험", "콘텐츠", "플랫폼", "앱"}
    parent = {l: l for l in labels}
    why = defaultdict(set)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b, reason):
        if a in parent and b in parent and a != b:
            parent[find(a)] = find(b)
            why[frozenset((a, b))].add(reason)

    for h, v in search.get("hosts", {}).items():
        if v.get("operator_subject"):
            ls = [l for l in v["services"] if l in parent]
            for a in ls[1:]:
                union(ls[0], a, f"같은 운영자 페이지 {h}")
    cores = {l: [c for c in query_variants(l.split(" / ", 1)[1]) if len(c) >= 2] for l in labels}
    for a in labels:
        for b in labels:
            if a < b:
                na, nb = a.split(" / ", 1)[1], b.split(" / ", 1)[1]
                shared = [c for c in cores[a] if c in nb and c not in alias_generic and len(c) >= 3] + \
                         [c for c in cores[b] if c in na and c not in alias_generic and len(c) >= 3]
                if shared:
                    union(a, b, f"핵심어 '{shared[0]}' 공유")
    groups = defaultdict(list)
    for l in labels:
        groups[find(l)].append(l)
    out = []
    for members in groups.values():
        if len(members) < 2:
            continue
        reasons = sorted({r for pair, rs in why.items() if pair <= set(members) for r in rs})
        out.append({"members": sorted(members), "reasons": reasons})
    return sorted(out, key=lambda g: -len(g["members"]))


# 8. 앱 분석 대상 고르기 ------------------------------------------------------------------------------------------

def play_meta(html: str):
    """Play 상세에서 설치 수 구간과 마지막 업데이트 날짜."""
    flat = re.sub(r"<[^>]+>", "|", html or "")
    m = re.search(r"\|([\d.,]+(?:천|만|억)?\+)\|+다운로드", flat)
    d = re.search(r"업데이트 날짜\|+(\d{4})\. (\d{1,2})\. (\d{1,2})\.", flat)
    return {"installs": m.group(1) if m else None,
            "updated": f"{d.group(1)}-{int(d.group(2)):02d}-{int(d.group(3)):02d}" if d else None}


def installs_floor(s):
    if not s:
        return None
    m = re.fullmatch(r"([\d.,]+)(천|만|억)?\+", s)
    if not m:
        return None
    return int(float(m.group(1).replace(",", "")) * {"천": 1e3, "만": 1e4, "억": 1e8, None: 1}[m.group(2)])


def app_priority(app, as_of: str, small=100_000, big=1_000_000, stale_years=2):
    """사용자가 적거나 오래 방치된 앱을 먼저 본다. 크고 최근에 관리되는 앱은 이미 알려진 자산이라 뒤로 뺀다."""
    if app.get("delisted"):
        return 0, "Play에서 내려감(보관본)"
    n = installs_floor(app.get("installs"))
    upd = app.get("updated")
    stale = bool(upd and upd < f"{int(as_of[:4]) - stale_years}{as_of[4:]}")
    if n is not None and n >= big and not stale:
        return 3, "대형·최근 관리(제외)"
    if stale and (n is None or n < small):
        return 0, "소규모·방치"
    if stale:
        return 1, "방치"
    if n is not None and n < small:
        return 1, "소규모"
    return 2, "중간"


def package_prefixes(apps: dict):
    """대상 명의 개발사 앱의 패키지 접두어. 두 단계(com.skplanet)를 쓰되, 다른 개발사 앱과 겹치면 세 단계(com.skt.skaf)로 좁힌다."""
    subj = [a for a in apps.values() if OWNER_SKP.search(a.get("developer") or "")]
    other = [a["app_id"].lower() for a in apps.values() if not OWNER_SKP.search(a.get("developer") or "")]
    out = set()
    for a in subj:
        labels = a["app_id"].lower().split(".")
        for n in (2, 3):
            pre = ".".join(labels[:n]) + "."
            if len(labels) > n and not any(o.startswith(pre) for o in other):
                out.add(pre)
                break
    return sorted(out)


def wayback_play_ids(net: Net, pc: dict, save, prefix: str, limit=400):
    """Wayback에 보관된 Play 상세 페이지 중 패키지 이름이 prefix로 시작하는 것: {패키지: 첫 보관 시각}."""
    key = f"cdx:{prefix}"
    if key not in pc["lists"]:
        url = ("http://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(f"play.google.com/store/apps/details?id={prefix}")
               + f"&matchType=prefix&fl=original,timestamp,statuscode&filter=statuscode:200&collapse=urlkey&limit={limit * 5}&output=json")
        rows = net.get(url, timeout=180) or []
        found = {}
        for o, t, _ in rows[1:]:
            m = re.search(r"[?&]id=([A-Za-z0-9_.]+)", o)
            if m and m.group(1).lower().startswith(prefix):
                found.setdefault(m.group(1), (t, o))
        pc["lists"][key] = {k: list(v) for k, v in list(found.items())[:limit]}
        save()
    return pc["lists"][key]


def archived_apps(net: Net, pc: dict, save, apps: dict, detail, as_of: str, miss_limit=15):
    """Play에서 내려간 대상 앱을 Wayback 보관본으로 찾는다. 보관된 상세 페이지의 개발사가 대상일 때만 남긴다."""
    from .appstore import app_details
    for prefix in package_prefixes(apps):
        misses = 0  # 접두어가 남의 앱으로 가득하면(com.real. 등) 연속 miss_limit개에서 그 접두어를 접는다
        for app_id, (ts, orig) in wayback_play_ids(net, pc, save, prefix).items():
            if misses >= miss_limit:
                break
            if app_id in apps:
                continue
            live = detail(app_id)
            if live.get("title") and live.get("developer"):
                if OWNER_SKP.search(live["developer"]):
                    apps[app_id] = {**live, "services": set(), "via": {"archive_prefix"}}
                    misses = 0
                else:
                    misses += 1
                continue  # Play에 살아 있고 다른 개발사 앱이면 대상 아님
            key = f"wb:{app_id}"
            if key not in pc["details"]:
                url = f"http://web.archive.org/web/{ts}id_/{orig}"
                html = net.get(url, as_json=False, timeout=90) or ""
                title = re.search(r"<title[^>]*>([^<]+)</title>", html)
                dev = re.search(r'itemprop="author".*?itemprop="name"[^>]*>([^<]+)<', html, re.S)
                det = app_details(html, orig)
                pc["details"][key] = {"app_id": app_id, "title": title.group(1).split(" - ")[0].strip() if title else None,
                                      "developer": det.get("developer") or (dev.group(1).strip() if dev else None),
                                      "policy_url": det.get("policy_url"), "website": det.get("website"),
                                      "archived_at": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", "installs": None, "updated": None}
                save()
            a = dict(pc["details"][key])
            if OWNER_SKP.search(a.get("developer") or "") or OWNER_SKP.search(a.get("title") or ""):
                apps[app_id] = {**a, "services": set(), "via": {"archive"}, "delisted": True}
                misses = 0
            else:
                misses += 1


def app_targets(conn, root: Path, subject: str, out_dir: Path, as_of: str, per=5, archive=True):
    """서비스 목록에서 앱 분석 대상을 고른다. 개발사가 상대 기관이나 대상과 맞는 앱만 남기고,
    대상 명의 개발자 페이지의 앱 전체를 더한다(서비스명으로 안 걸리는 곁가지 앱)."""
    from .appstore import app_details, app_ids, name_matches
    out_dir.mkdir(parents=True, exist_ok=True)
    # Play 페이지는 장당 ~1MB라 본문은 캐시하지 않고 뽑은 값(앱 ID 목록, 상세 필드)만 play-parsed.json에 둔다
    net = Net(None, delay=1.0)
    pc_path = out_dir / "play-parsed.json"
    pc = json.loads(pc_path.read_text(encoding="utf-8")) if pc_path.exists() else {"lists": {}, "details": {}}
    apps, dev_pages = {}, set()

    def save():
        pc_path.write_text(json.dumps(pc, ensure_ascii=False), encoding="utf-8")

    def ids(url):
        if url not in pc["lists"]:
            html = net.get(url, as_json=False)
            if html is None:
                return []
            pc["lists"][url] = app_ids(html)
            save()
        return pc["lists"][url]

    def detail(app_id):
        if app_id not in pc["details"]:
            url = f"https://play.google.com/store/apps/details?id={app_id}&hl=ko&gl=KR"
            html = net.get(url, as_json=False) or ""
            title = re.search(r"<title[^>]*>([^<]+)</title>", html)
            dev = re.search(r'href="(/store/apps/(?:dev|developer)\?id=[^"]+)"', html)
            pc["details"][app_id] = {"app_id": app_id, "title": title.group(1).replace(" - Google Play 앱", "").strip() if title else None,
                                     **app_details(html, url), **play_meta(html),
                                     "dev_page": dev.group(1).replace("&amp;", "&") if dev else None}
            save()
        return dict(pc["details"][app_id])

    def keep(a, org):
        devn = a.get("developer") or ""
        return (name_matches(org, devn) or name_matches(subject, devn) or re.search(OWNER_SKP, devn)
                or org == "SK텔레콤" and re.search(r"sk\s*telecom|에스케이텔레콤", devn, re.I))

    for s in services(conn, subject, root, as_of):
        names = [s["service"]] if s["service"] != "(서비스 열 없음)" and not generic_service_column(s["service"]) else []
        label = f"{s['counterparty']} / {s['service']}"
        for q in dict.fromkeys(k for n in names for k in service_keys(n)[:2]):
            for app_id in ids(f"https://play.google.com/store/search?q={urllib.parse.quote(q)}&c=apps&hl=ko&gl=KR")[:per]:
                a = apps.get(app_id) or detail(app_id)
                if keep(a, s["counterparty"]):
                    a.setdefault("services", set()).add(label)
                    a.setdefault("via", set()).add("service")
                    apps[app_id] = a
                    if re.search(OWNER_SKP, a.get("developer") or "") and a.get("dev_page"):
                        dev_pages.add(a["dev_page"])
    # 대상 이름으로도 검색한다(서비스 이름으로 안 걸리는 대상 명의 개발자 계정: 예 "SK 플래닛_컬러링")
    for q in dict.fromkeys([*name_variants(subject), "SK planet"]):
        for app_id in ids(f"https://play.google.com/store/search?q={urllib.parse.quote(q)}&c=apps&hl=ko&gl=KR")[:20]:
            a = apps.get(app_id) or detail(app_id)
            if re.search(OWNER_SKP, a.get("developer") or "") and a.get("dev_page"):
                dev_pages.add(a["dev_page"])
    for page in sorted(dev_pages):
        for app_id in ids("https://play.google.com" + page + "&hl=ko&gl=KR"):
            a = apps.get(app_id) or detail(app_id)
            a.setdefault("services", set())
            a.setdefault("via", set()).add("developer_page")
            apps[app_id] = a
    if archive:
        archived_apps(net, pc, save, apps, detail, as_of)
    rows = []
    for a in apps.values():
        pr, why = app_priority(a, as_of)
        rows.append({**a, "services": sorted(a["services"]), "via": sorted(a["via"]), "priority": pr, "priority_reason": why})
    rows.sort(key=lambda r: (r["priority"], installs_floor(r.get("installs")) or 0, r.get("updated") or ""))
    res = {"as_of": as_of, "apps": rows}
    (out_dir / "app_targets.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


# 9. 레코드만 남은 호스트 후보 ------------------------------------------------------------------------------------------

def latest_cert(net: Net, host: str):
    """crt.sh에서 이 호스트(정확히 같은 이름 또는 상위 와일드카드)에 발급된 가장 최근 인증서. 대상 서버에는 접속하지 않는다."""
    parent = host.split(".", 1)[1] if host.count(".") >= 2 else None
    best = None
    for q in [host] + ([f"*.{parent}"] if parent else []):
        for r in net.get(f"https://crt.sh/?q={urllib.parse.quote(q)}&output=json", timeout=120) or []:
            nb = r.get("not_before") or ""
            if not best or nb > best["not_before"]:
                org = re.search(r"O=([^,]+)", r.get("issuer_name") or "")
                best = {"not_before": nb[:10], "name": r.get("common_name"), "issuer": org.group(1) if org else r.get("issuer_name"),
                        "id": r.get("id")}
    return best


def stale_records(out_dir: Path, as_of: str, years=2):
    """대상 근거가 있는(대상 등록 도메인이거나 대상 명의 인증서가 있던) 호스트 중, 공개 DNS는 아직 풀리는데
    최근 years년 안에 어떤 인증서도 발급되지 않은 것. 서버는 내렸는데 DNS 레코드만 남았을 수 있다(후보, 확인은 내부 대조).
    대상 명의 인증서가 끊기고 다른 주체의 인증서가 새로 발급된 호스트는 사업 이관으로 본다."""
    B = json.loads((out_dir / "bands.json").read_text(encoding="utf-8"))
    subj = set(B["subject_registered_domains"])
    net = Net(None, delay=2.0)
    since = f"{int(as_of[:4]) - years}{as_of[4:]}"
    rows = []
    for h, v in sorted(B["hosts"].items()):
        ips = v.get("ips") or []
        if not ips or v.get("cdn") or any(PRIVATE_RE.match(ip) for ip in ips):
            continue
        ct = (v.get("ct_org") or {}).get("last") or ""
        if registered_domain(h) not in subj and not ct:
            continue
        lc = latest_cert(net, h)
        recent = bool(lc and lc["not_before"] >= since)
        if recent and ct and ct[:10] < since:
            status = "이관 추정(대상 명의 인증서는 끊기고 다른 인증서가 최근 발급)"
        elif recent:
            status = "운영 중(최근 인증서)"
        else:
            status = "레코드만 남은 후보(최근 인증서 없음)"
        rows.append({"host": h, "ip": ips[0], "grade": v.get("grade"), "subject_cert_last": ct[:10] or None,
                     "latest_cert": lc, "status": status})
    res = {"as_of": as_of, "since": since, "rows": rows}
    (out_dir / "stale_records.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res

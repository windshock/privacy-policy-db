"""층별 관계 상세 그래프: 원청 → SK플래닛 → 서비스 → 호스트 → IP 대역(/24).

입력: data/db/policy.sqlite(빌드된 DB), data/assets-private/assets.json·guess.json(ppdb assets / assets-guess 결과).
출력: docs/overview/skplanet-layers.{html,png}
실행: python3 scripts/overview/make_layers.py
"""
import html
import json
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ppdb import assets  # noqa: E402

AS_OF = "2026-12-15"
SUBJECT = "SK플래닛"
OWN_BRANDS = {"skplanet.com", "skplanet.co.kr", "skplanet.ai", "okcashbag.com", "syrup.co.kr", "11st.co.kr", "gifticon.com",
              "smartwallet.co.kr", "couponhappy.co.kr", "skp-mydata.co.kr", "ocbpass.co.kr", "okonepass.com", "syruppay.co.kr"}
CASE_ROW_SERVICE = {"S01": "행복커뮤니티", "S02": "해피해빗", "S07": "행복두끼 기부", "S08": "행복얼라이언스",
                    "S11": "행복충전", "doc": "AIR (사례 문서)"}
MAX_HOSTS_PER_SERVICE = 6
SUBJECT_BANDS = {}  # ppdb assets-bands 결과(대상이 쓰는 /24)
BJ_HOSTS = {}       # ppdb assets-bands 결과의 호스트별 등급

PAL = {"policy": "#8a8880", "play": "#2a78d6", "ct_org": "#eb6834", "guess": "#c98500", "dns": "#b9b7b0",
       "out_subject": "#2a78d6", "out_skt": "#1baf7a", "out_cloud": "#9a988f", "out_other": "#6250d6"}


def norm_service(name):
    n = re.sub(r"\s+", "", name or "")
    n = n.replace("T우주LITE", "T우주LITE")
    return n


def owner_kind(owner_text):
    t = owner_text.lower()
    if re.search(r"sk\s*planet|skplanet|syrup", t):
        return "out_subject"
    if re.search(r"sktelecom|sk telecom|skb-as|sk broadband|sknet|sk co\.", t):
        return "out_skt"
    if re.search(r"amazon|cloudflare|akamai|google|fastly|microsoft|wix|naver cloud|ntruss|alibaba|vercel|github", t):
        return "out_cloud"
    return "out_other"


def build():
    conn = sqlite3.connect(ROOT / "data/db/policy.sqlite")
    conn.row_factory = sqlite3.Row
    svcs = assets.services(conn, SUBJECT, ROOT, AS_OF)
    A = json.loads((ROOT / "data/assets-private/assets.json").read_text(encoding="utf-8"))
    G = json.loads((ROOT / "data/assets-private/guess.json").read_text(encoding="utf-8"))
    bp = ROOT / "data/assets-private/bands.json"
    global SUBJECT_BANDS, BJ_HOSTS
    BJ = json.loads(bp.read_text(encoding="utf-8")) if bp.exists() else {"bands": {}, "hosts": {}}
    SUBJECT_BANDS = BJ["bands"]
    BJ_HOSTS = BJ["hosts"]
    H = A["hosts"]

    principals = {}          # org -> {kinds, n}
    services = {}            # key -> {label, org}
    edges = []               # (from_id, to_id, style, label)
    for s in svcs:
        if not s["capture_ids"]:
            continue  # 사례 조사에만 있는 후보는 방침 그래프에 넣지 않는다
        org = s["counterparty"]
        p = principals.setdefault(org, {"kinds": set(), "tasks": set()})
        p["kinds"] |= set(s["kinds"])
        p["tasks"] |= set(s["tasks"])
        if s["service"] == "(서비스 열 없음)":
            task = sorted(s["tasks"], key=len)[0] if s["tasks"] else ""
            key = f"svc:{org}:-"
            label = f"({org}) {task[:22]}" if task else f"({org})"
        else:
            key = f"svc:{org}:{norm_service(s['service'])}"
            label = s["service"]
        if key not in services:
            services[key] = {"label": label, "org": org, "kinds": set(s["kinds"]), "name_source": s.get("name_source"),
                             "hostkey": f"{org} / {s['service']}"}
        else:
            services[key]["kinds"] |= set(s["kinds"])
    # 같은 서비스 묶음: 확정(service_aliases.json)은 실선, 후보(ppdb assets-aliases)는 점선
    by_label = {sv["hostkey"]: k for k, sv in services.items() if sv.get("hostkey")}
    conf = ROOT / "case-studies/skplanet/service_aliases.json"
    cand = ROOT / "data/assets-private/service_alias_candidates.json"
    cdoc = json.loads(conf.read_text(encoding="utf-8")) if conf.exists() else {}
    rejected = {frozenset(g["members"]) for g in cdoc.get("rejected", [])}
    groups = [(g["members"], "alias") for g in cdoc.get("groups", [])]
    groups += [(g["members"], "alias_cand") for g in (json.loads(cand.read_text(encoding="utf-8")) if cand.exists() else [])
               if frozenset(g["members"]) not in rejected]
    seen_pairs = set()
    for members, st in groups:
        keys = [by_label[m] for m in members if m in by_label]
        for a, b in zip(keys, keys[1:]):
            if frozenset((a, b)) not in seen_pairs:
                seen_pairs.add(frozenset((a, b)))
                edges.append((a, b, st, ""))
    # 원청 → SK플래닛
    for org, p in principals.items():
        k = p["kinds"]
        style = "both" if ({"outsourcing", "sub_outsourcing"} & k and "third_party_provision" in k) else \
            ("provide" if k == {"third_party_provision"} else "entrust")
        edges.append((f"org:{org}", "hub", style, ""))
    # SK플래닛 → 서비스
    for key, sv in services.items():
        edges.append(("hub", key, "policy", ""))
    # 서비스 → 호스트
    hosts = {}

    def add_host(h, src_style, svc_key):
        if h not in hosts:
            v = H.get(h)
            ips = v["dns"]["ips"] if v else []
            owners = v.get("owners", []) if v else []
            hosts[h] = {"ips": ips, "owners": owners, "styles": set()}
        hosts[h]["styles"].add(src_style)
        edges.append((svc_key, f"host:{h}", src_style, ""))

    per_service = defaultdict(int)
    # 여러 서비스에 똑같이 붙는 회사 공통 도메인(방침·대표 사이트)은 서비스 근거가 아니므로 뺀다
    links = defaultdict(set)
    for h, v in H.items():
        for lab in v["services"]:
            links[h].add(lab)
    generic = {h for h, labs in links.items() if len(labs) >= 4 or h.startswith("privacy.")}
    for key, sv in services.items():
        cand = []
        for h, v in H.items():
            if sv["hostkey"] not in v["services"]:
                continue
            srcs = v["sources"]
            if any(x.startswith("play:") for x in srcs):
                cand.append((0, h, "play"))
            elif set(srcs) & {"policy_text", "case_asset"}:
                cand.append((1, h, "policy"))
        for _, h, style in sorted(cand):
            if per_service[key] >= MAX_HOSTS_PER_SERVICE or h in generic:
                continue
            add_host(h, style, key)
            per_service[key] += 1
    # 이름 추측 결과(와일드카드 아님)
    for f in G["found"]:
        if f["wildcard_dns"]:
            continue
        svc_name = CASE_ROW_SERVICE.get(f["row"])
        if not svc_name:
            continue
        key = next((k for k, sv in services.items() if norm_service(svc_name) in norm_service(sv["label"])), None)
        if key is None:
            key = f"svc:case:{f['row']}"
            services.setdefault(key, {"label": svc_name, "org": "(사례 문서)", "kinds": {"case"}, "hostkey": ""})
            edges.append(("hub", key, "case", ""))
        hosts.setdefault(f["host"], {"ips": f["ips"], "owners": f.get("owners", []), "styles": set()})
        hosts[f["host"]]["styles"].add("guess")
        edges.append((key, f"host:{f['host']}", "guess", ""))
    # SK플래닛 명의 인증서: 자사 브랜드가 아닌 도메인, 해석되고 2024년 이후 갱신
    ct_key = "svc:ct"
    services[ct_key] = {"label": "서비스 미상 (SK플래닛 명의 인증서)", "org": "", "kinds": {"ct"}, "hostkey": ""}
    edges.append(("hub", ct_key, "ct_org", ""))
    for h, v in H.items():
        if "ct_org" not in v["sources"] or not v["dns"]["ips"]:
            continue
        if assets.registered_domain(h) in OWN_BRANDS:
            continue
        if ((v.get("ct_org") or {}).get("last") or "") < "2024":
            continue
        hosts.setdefault(h, {"ips": v["dns"]["ips"], "owners": v.get("owners", []), "styles": set()})
        hosts[h]["styles"].add("ct_org")
        edges.append((ct_key, f"host:{h}", "ct_org", ""))
    # 웹 검색(ppdb assets-search)으로 찾은 방침·약관 페이지: 운영자가 SK플래닛이거나 SK플래닛 대역 안인 호스트만
    sp = ROOT / "data/assets-private/search.json"
    if sp.exists():
        S = json.loads(sp.read_text(encoding="utf-8"))
        op_key = "svc:opsearch"
        for h, v in S["hosts"].items():
            g = BJ["hosts"].get(h, {})
            if not (v["operator_subject"] or g.get("grade") in ("A", "B", "C")):
                continue
            hosts.setdefault(h, {"ips": v["dns"]["ips"], "owners": v.get("owners", []), "styles": set()})
            style = "operator" if v["operator_subject"] else "search"
            linked = False
            for lab in v["services"]:
                key = next((k for k, sv in services.items() if sv.get("hostkey") == lab), None)
                if key:
                    edges.append((key, f"host:{h}", style, ""))
                    linked = True
            if not linked:
                if op_key not in services:
                    services[op_key] = {"label": "SK플래닛 운영자 문형 검색 (약관·방침·동의서)", "org": "", "kinds": {"search"},
                                        "hostkey": ""}
                    edges.append(("hub", op_key, "policy", ""))
                edges.append((op_key, f"host:{h}", style, ""))
    # 공개 APK 문자열(ppdb assets-apk)에서 나온 호스트: 등급(A·B·C)이 붙은 것만, 앱이 걸린 서비스에 잇는다
    for h, g in BJ["hosts"].items():
        apps = [x[4:] for x in g.get("sources", []) if x.startswith("apk:")]
        if not apps or g.get("grade") not in ("A", "B", "C"):
            continue
        hosts.setdefault(h, {"ips": g.get("ips", []), "owners": g.get("owners", []), "styles": set()})
        hosts[h]["styles"].add("apk")
        for lab in g.get("services", []):
            key = next((k for k, sv in services.items() if sv.get("hostkey") == lab), None)
            if key:
                edges.append((key, f"host:{h}", "apk", ""))
    # SK플래닛 대역의 근거 호스트(자사 브랜드 포함)를 대역마다 최대 3개 넣는다. 근거 종류별로 선 모양을 다르게 한다
    seed_key = "svc:seed"
    seed_style = {"cert": "ct_org", "registrant": "registrant", "ip_owner": "ipowner", "operator": "operator"}
    added = False
    for band, sb in SUBJECT_BANDS.items():
        for h, kinds in list(sb["seed_hosts"].items())[:3]:
            if not added:
                services[seed_key] = {"label": "SK플래닛 근거 호스트 (인증서·도메인 등록인·IP 등록 정보)", "org": "",
                                      "kinds": {"seed"}, "hostkey": ""}
                edges.append(("hub", seed_key, "policy", ""))
                added = True
            hv = BJ["hosts"].get(h, {})
            hosts.setdefault(h, {"ips": hv.get("ips", []), "owners": hv.get("owners", []), "styles": set()})
            edges.append((seed_key, f"host:{h}", seed_style[kinds[0]], ""))
    # 호스트 → /24
    bands = {}
    for h, hv in hosts.items():
        if not hv["ips"]:
            continue
        ip = hv["ips"][0]
        band = ip.rsplit(".", 1)[0] + ".0/24"
        o = hv["owners"][0] if hv["owners"] else {}
        holder = (o.get("asns") or ["?"])[0]
        holder = re.sub(r"^AS\d+\s+", "", holder).split(" - ")[-1][:28]
        text = json.dumps(o, ensure_ascii=False)
        b = bands.setdefault(band, {"owner": holder, "net": o.get("netname") or "", "kind": owner_kind(text), "hosts": set()})
        b["hosts"].add(h)
        edges.append((f"host:{h}", f"band:{band}", "dns_subj" if band in SUBJECT_BANDS else "dns", ""))
    # C 등급(이름 형제): 형제가 있는 SK플래닛 대역으로 점선을 잇는다
    for h in list(hosts):
        g = BJ["hosts"].get(h, {})
        sib = g.get("sibling_of")
        if g.get("grade") == "C" and sib:
            sb = BJ["hosts"].get(sib, {}).get("band")
            if sb:
                bands.setdefault(sb, {"owner": "", "net": "", "kind": "out_subject", "hosts": set()})
                edges.append((f"host:{h}", f"band:{sb}", "sibling", ""))
    # 그림의 호스트와 이어지지 않아도 SK플래닛이 쓰는 대역(ppdb assets-bands)은 모두 서버층에 넣는다
    for band, sb in SUBJECT_BANDS.items():
        holder = re.sub(r"^AS\d+\s+", "", sb.get("owner") or "?").split(" - ")[-1][:28]
        bands.setdefault(band, {"owner": holder, "net": "", "kind": "out_subject", "hosts": set()})
    return principals, services, hosts, bands, edges


def layout(principals, services, hosts, bands, edges):
    cols = {
        0: [f"org:{o}" for o in principals],
        1: ["hub"],
        2: list(services),
        3: [f"host:{h}" for h in hosts],
        4: [f"band:{b}" for b in bands],
    }
    adj = defaultdict(set)
    for a, b, _, _ in edges:
        adj[a].add(b)
        adj[b].add(a)
    # 서비스 열은 원청 순서로 묶고, 그 뒤 열들은 이웃 평균 위치(바리센터)로 정렬해 교차를 줄인다
    order0 = sorted(cols[0], key=lambda n: (-len([s for s in services.values() if f"org:{s['org']}" == n]), n))
    cols[0] = order0
    pos = {n: i for i, n in enumerate(order0)}
    org_rank = {n[4:]: i for i, n in enumerate(order0)}
    cols[2] = sorted(cols[2], key=lambda k: (org_rank.get(services[k]["org"], 999), services[k]["label"]))
    for _ in range(4):
        for ci in (3, 4):
            prev = {n: i for i, n in enumerate(cols[ci - 1])}
            cols[ci] = sorted(cols[ci], key=lambda n: (sum(prev.get(m, 0) for m in adj[n] if m in prev) /
                              len([m for m in adj[n] if m in prev])) if any(m in prev for m in adj[n]) else 1e6)
    return cols


def render(principals, services, hosts, bands, edges, cols):
    e = html.escape
    X = {0: 40, 1: 420, 2: 640, 3: 1120, 4: 1600}
    Wd = {0: 300, 1: 150, 2: 380, 3: 360, 4: 330}
    RH = 26
    top = 280
    n_rows = max(len(c) for c in cols.values())
    H_px = top + n_rows * RH + 200
    coords = {}
    for ci, nodes in cols.items():
        span = len(nodes) * RH
        y0 = top + (n_rows * RH - span) / 2 if ci in (0, 1, 2, 4) else top
        for i, n in enumerate(nodes):
            coords[n] = (X[ci], y0 + i * RH, ci)
    hub_y = top + n_rows * RH / 2
    coords["hub"] = (X[1], hub_y - 60, 1)
    svg, divs = [], []
    style_map = {
        "entrust": ("#2a78d6", "", 2.2), "provide": ("#eb6834", "", 2.2), "both": ("#6250d6", "", 2.2),
        "policy": ("#8a8880", "", 1.4), "case": ("#8a8880", "4 4", 1.4), "play": ("#2a78d6", "", 1.6),
        "ct_org": ("#eb6834", "7 5", 1.6), "guess": ("#c98500", "2 4", 2.0), "dns": ("#c8c6bf", "", 1.2),
        "dns_subj": ("#2a78d6", "", 2.4), "alias": ("#0f766e", "", 2.0), "alias_cand": ("#14b8a6", "2 3", 1.6), "operator": ("#16a34a", "", 2.2), "search": ("#86efac", "4 3", 1.4), "apk": ("#f59e0b", "6 3", 1.8), "sibling": ("#2a78d6", "3 4", 2.2), "registrant": ("#2a78d6", "7 5", 1.6), "ipowner": ("#6250d6", "7 5", 1.6),
    }
    for a, b, st, _ in edges:
        if a not in coords or b not in coords:
            continue
        xa, ya, ca = coords[a]
        xb, yb, cb = coords[b]
        if a == "hub":
            xa, ya = X[1] + Wd[1], hub_y
        else:
            xa, ya = xa + Wd[ca], ya + RH / 2 - 2
        if b == "hub":
            xb, yb = X[1], hub_y
        else:
            yb = yb + RH / 2 - 2
        col, dash, wdt = style_map[st]
        mx = (xa + xb) / 2
        svg.append(f'<path d="M{xa:.0f},{ya:.0f} C{mx:.0f},{ya:.0f} {mx:.0f},{yb:.0f} {xb:.0f},{yb:.0f}" fill="none" stroke="{col}" '
                   f'stroke-width="{wdt}" stroke-opacity="0.85"{f" stroke-dasharray=\"{dash}\"" if dash else ""}/>')
    kind_txt = {"outsourcing": "위탁", "third_party_provision": "제공", "sub_outsourcing": "재위탁"}
    for n, (x, y, ci) in coords.items():
        if n == "hub":
            divs.append(f'<div class="hub" style="left:{x}px;top:{hub_y - 60}px;width:{Wd[1]}px;height:120px">'
                        f'SK플래닛<small>원청 {len(principals)}곳이 가리킴</small></div>')
            continue
        if n.startswith("org:"):
            org = n[4:]
            ks = "·".join(sorted({kind_txt.get(k, k) for k in principals[org]["kinds"]}))
            divs.append(f'<div class="nd org" style="left:{x}px;top:{y}px;width:{Wd[0]}px"><b>{e(org)}</b><span>{e(ks)}</span></div>')
        elif n.startswith("svc:"):
            sv = services[n]
            cls = "nd svc ct" if n == "svc:ct" else ("nd svc seed" if n == "svc:seed" else ("nd svc case" if n.startswith("svc:case") else "nd svc"))
            org = f'<span>{e(sv["org"])}</span>' if sv["org"] and not sv["label"].startswith("(") else ""
            divs.append(f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{Wd[2]}px">{e(sv["label"])}{org}</div>')
        elif n.startswith("host:"):
            h = n[5:]
            hv = hosts[h]
            grade = BJ_HOSTS.get(h, {}).get("grade")
            inb = grade in ("A", "B") or any(ip.rsplit(".", 1)[0] + ".0/24" in SUBJECT_BANDS for ip in hv["ips"])
            mark = ("found " if h == "rbt.nate.com" else "") + ("inband" if inb else ("sib" if grade == "C" else ""))
            divs.append(f'<div class="nd host {mark}" style="left:{x}px;top:{y}px;width:{Wd[3]}px">{e(h)}'
                        f'{"" if hv["ips"] else "<span>해석 안 됨</span>"}</div>')
        elif n.startswith("band:"):
            b = bands[n[5:]]
            # 서로 다른 서비스의 서로 다른 호스트가 같은 대역에 있을 때만 강조(호스트 하나가 여러 서비스에 걸린 것은 제외)
            svc_of = {h: frozenset(a for a, bb, st, _ in edges if bb == f"host:{h}" and a.startswith("svc:")) for h in b["hosts"]}
            shared = len(b["hosts"]) > 1 and len(set().union(*svc_of.values())) > 1 and len(set(svc_of.values())) > 1
            subj = n[5:] in SUBJECT_BANDS
            kind = "out_subject" if subj else b["kind"]
            divs.append(f'<div class="nd band {kind} {"shared" if shared else ""}" style="left:{x}px;top:{y}px;width:{Wd[4]}px">'
                        f'{e(n[5:])}<span>{(f"<b class=skp>SK플래닛 근거 {len(SUBJECT_BANDS[n[5:]]["seed_hosts"])}</b> · ") if subj else ""}'
                        f'{e(b["owner"])} · {len(b["hosts"])}</span></div>')
    heads = [(0, "① 방침 관계층: 원청", "남의 방침에서 SK플래닛을 적은 곳(역방향 조회)"),
             (2, "② 서비스층", "방침의 서비스 열·업무"),
             (3, "③ 도메인층: 호스트", "앱스토어·방침 URL·이름 추측·인증서"),
             (4, "④ 서버층: IP 대역(/24)", "공개 DNS·RIPEstat·KRNIC · 끝 숫자=그림의 호스트 수 · 파랑=SK플래닛 대역")]
    for ci, t, s in heads:
        divs.append(f'<div class="colh" style="left:{X[ci]}px;width:{Wd[ci] + (150 if ci == 0 else 0)}px"><b>{e(t)}</b><span>{e(s)}</span></div>')
    legend = """
<div class="legend">
 <div><b>원청 → SK플래닛</b><i style="border-color:#2a78d6"></i>위탁 <i style="border-color:#eb6834"></i>제3자 제공 <i style="border-color:#6250d6"></i>둘 다</div>
 <div><b>서비스 → 호스트 근거</b><i style="border-color:#2a78d6"></i>앱스토어(개발사 일치) <i style="border-color:#8a8880"></i>방침 원문·사례 문서 URL
   <i class="d" style="border-color:#c98500"></i>사업 단어 이름 추측 <i class="d2" style="border-color:#eb6834"></i>SK플래닛 명의 인증서
   <i class="d2" style="border-color:#2a78d6"></i>도메인 등록인 SK플래닛 <i class="d2" style="border-color:#6250d6"></i>IP 등록 정보 SK플래닛</div>
 <div><b>호스트 → 대역</b><i style="border-color:#2a78d6;border-top-width:3px"></i>SK플래닛 대역으로 감 <i class="d" style="border-color:#2a78d6;border-top-width:3px"></i>이름 형제(C등급: 같은 도메인·같은 핵심 이름, CDN 뒤·인접 대역 포함) <i style="border-color:#c8c6bf"></i>그 밖의 대역</div>
 <div><b>IP 대역 소유</b><s style="background:#2a78d6"></s>SK플래닛(인증서·도메인 등록인·IP 등록 정보 근거) <s style="background:#1baf7a"></s>SKT·SKB·SK㈜ <s style="background:#9a988f"></s>클라우드·CDN <s style="background:#6250d6"></s>기타
   · <u>주황 테두리</u> = 서로 다른 서비스가 같은 대역을 씀
   · 호스트 <u>파랑 실선 테두리</u> = A·B등급(근거 또는 대역 안), <u>파랑 점선 테두리</u> = C등급(이름 형제)</div>
</div>"""
    W_px = 1990
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>층별 관계 상세 — SK플래닛 사례</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#f4f3ef;font-family:"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;color:#0b0b0b}}
.viz-root{{position:relative;width:{W_px}px;height:{H_px}px}}
h1{{position:absolute;left:40px;top:24px;font-size:32px;font-weight:800;letter-spacing:-.5px}}
.sub{{position:absolute;left:40px;top:68px;font-size:16px;color:#52514e;width:1880px;line-height:1.5}}
.legend{{position:absolute;left:40px;top:118px;font-size:14px;color:#52514e;line-height:1.9}}
.legend b{{color:#0b0b0b;margin-right:10px}}
.legend i{{display:inline-block;width:28px;border-top:2.5px solid;margin:0 6px 0 12px;vertical-align:middle}}
.legend i.d{{border-top-style:dotted}}.legend i.d2{{border-top-style:dashed}}
.legend s{{display:inline-block;width:12px;height:12px;border-radius:3px;margin:0 5px 0 12px;vertical-align:-1px}}
.colh{{position:absolute;top:{top - 46}px;font-size:16px}}
.colh b{{display:block;font-weight:800}}.colh span{{font-size:13px;color:#7a7873}}
svg{{position:absolute;left:0;top:0}}
.nd{{position:absolute;height:22px;padding:0 8px;border-radius:6px;background:#fcfcfb;border:1px solid #dcdad3;font-size:13px;line-height:20px;
white-space:nowrap;overflow:hidden;text-overflow:ellipsis;display:flex;gap:8px;align-items:center}}
.nd span{{color:#7a7873;font-size:12px;margin-left:auto}}
.org b{{font-weight:800}}
.svc{{border-left:4px solid #8a8880}}.svc.seed{{border-left-color:#2a78d6;font-weight:800;color:#1d5fae}}.svc.ct{{border-left-color:#eb6834;font-weight:800;color:#b84a1e}}.svc.case{{border-left-color:#c98500}}
.host{{font-family:"SF Mono",Menlo,monospace;font-size:12.5px}}
.host.found{{background:#fdf0e9;border-color:#eb6834;font-weight:800}}
.band{{font-family:"SF Mono",Menlo,monospace;font-size:12.5px;border-left:5px solid}}
.band span{{font-family:"Apple SD Gothic Neo",sans-serif}}
.band.out_subject{{border-left-color:#2a78d6}}.band.out_skt{{border-left-color:#1baf7a}}.band.out_cloud{{border-left-color:#9a988f}}.band.out_other{{border-left-color:#6250d6}}
.band.shared{{border-top:2px solid #eb6834;border-right:2px solid #eb6834;border-bottom:2px solid #eb6834;background:#fdf6f1}}
.host.inband{{border:2px solid #2a78d6}}.host.sib{{border:2px dashed #2a78d6}}
.skp{{color:#1d5fae;font-weight:800}}
.hub{{position:absolute;background:#0b2a4f;color:#fff;border-radius:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:22px;font-weight:800}}
.hub small{{font-size:13px;font-weight:600;color:#cfe0f5;margin-top:6px}}
.foot{{position:absolute;left:40px;bottom:24px;font-size:13px;color:#7a7873;width:1900px;line-height:1.6}}
</style></head><body><div class="viz-root">
<h1>층별 관계 상세 — 원청에서 IP 대역까지 (SK플래닛 사례)</h1>
<div class="sub">왼쪽에서 오른쪽으로 한 열이 한 층이다. 선 하나가 근거 하나이고, 선 모양이 근거 종류다. 데이터: {AS_OF} DB와 자산 조회 결과(공개 자료).</div>
{legend}
<svg width="{W_px}" height="{H_px}">{''.join(svg)}</svg>
{''.join(divs)}
<div class="foot">서비스당 호스트는 근거가 강한 순으로 최대 {MAX_HOSTS_PER_SERVICE}개. 인증서 열은 SK플래닛 자사 브랜드 도메인을 빼고, 해석되며 2024년 이후 갱신된 것만 넣었다. SK플래닛 대역(ppdb assets-bands)은 대역마다 근거 호스트를 최대 3개 넣었다.
대역 소유는 공개 등록 정보일 뿐 운영 주체가 아니다. 생성: python3 scripts/overview/make_layers.py</div>
</div></body></html>""", W_px, H_px


def main():
    principals, services, hosts, bands, edges = build()
    cols = layout(principals, services, hosts, bands, edges)
    doc, w, h = render(principals, services, hosts, bands, edges, cols)
    out = ROOT / "docs/overview/skplanet-layers.html"
    out.write_text(doc, encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg.goto(out.as_uri())
        pg.wait_for_timeout(400)
        pg.locator(".viz-root").screenshot(path=str(out.with_suffix(".png")))
        b.close()
    print(len(principals), "principals,", len(services), "services,", len(hosts), "hosts,", len(bands), "bands")


if __name__ == "__main__":
    main()

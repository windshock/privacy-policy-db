"""SK플래닛 사례 그림. 실행: python3 scripts/overview/make_stack.py → docs/overview/skplanet-stack.{html,png}

공개 자료만으로 만든 그림이라 호스트·대역을 그대로 싣는다(2026-12-15 사용자 결정).
"""
import html
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

W, H = 1900, 1420
X0, PW, PD = 50, 1230, 210          # 판의 왼쪽, 폭, 깊이
SLX, SLY = 0.62, 0.42                # 깊이 방향 기울기
LAYER_Y = [250, 520, 790, 1060]      # 각 판의 뒤쪽 가장자리 y
C = {"known": "#2a78d6", "match": "#1baf7a", "candidate": "#eda100", "found": "#eb6834", "ink": "#3a3936",
     "muted": "#8a8880", "plane": "#ffffff"}


def P(layer, u, v):
    """판 위 좌표(u: 가로 0~PW, v: 깊이 0~PD)를 화면 좌표로."""
    return X0 + u + v * SLX, LAYER_Y[layer] + v * SLY


# 사슬 5개: 열 위치 u, 판정 색, 각 층의 라벨(실제, 가림)
CHAINS = [
    {"u": 230, "vk": "known", "org": "밀알복지재단", "svc": "OK캐쉬백 기부", "dom": ("okcashbag.com", "okcashbag.com"),
     "srv": ("203.235.201.0/24", "SK플래닛 대역"), "band": None},
    {"u": 430, "vk": "match", "org": "SK텔레콤", "svc": "문자매니저", "dom": ("msgmgr.tworld.co.kr", "SKT 도메인 호스트"),
     "srv": (".213.70", "대역 A"), "band": "A"},
    {"u": 620, "vk": "match", "org": "SK텔레콤", "svc": "V컬러링", "dom": ("vcoloring.com", "V컬러링 도메인"),
     "srv": (".213.58", "대역 A"), "band": "A"},
    {"u": 810, "vk": "candidate", "org": "SK텔레콤", "svc": "행복커뮤니티", "dom": ("nuguadmin.happyconnect.co.kr", "협력기관 관리 서버"),
     "srv": (".213.111", "대역 A"), "band": "A"},
    {"u": 1100, "vk": "found", "org": None, "svc": None, "dom": ("rbt.nate.com", "타사 도메인 호스트"),
     "srv": ("211.234.244.0/24", "대역 B"), "band": None},
]

import json as _json

_P = REPO / "data/assets-private"
_A = _json.loads((_P / "assets.json").read_text(encoding="utf-8")) if (_P / "assets.json").exists() else {"hosts": {}, "services": []}
_B = _json.loads((_P / "bands.json").read_text(encoding="utf-8")) if (_P / "bands.json").exists() else {"hosts": {}, "bands": {}}
N_HOSTS = len(_A["hosts"]) + sum(1 for h in _B["hosts"] if h not in _A["hosts"])
N_RESOLV = sum(bool(v.get("ips")) for v in _B["hosts"].values())
GRADES = {g: sum(v.get("grade") == g for v in _B["hosts"].values()) for g in ("A", "B", "C")}
SEED_KO = {"cert": "인증서", "registrant": "등록인", "ip_owner": "IP 등록"}


def grade_tag(host):
    v = _B["hosts"].get(host, {})
    g = v.get("grade")
    if g == "A":
        return f"A·{'+'.join(SEED_KO.get(k, k) for k in v.get('seeds', []))}"
    return {"B": "B·대역 안", "C": "C·이름 형제"}.get(g, "")


LAYERS = [
    ("① 방침 관계층", "남의 방침 1,648개(534곳)에서 뽑은 위탁·제공 관계 약 11.3만 건",
     "역방향 조회: '수탁자 = SK플래닛'인 방침만 남긴다 → 원청 21곳"),
    ("② 서비스층", "그 관계의 서비스 열·업무에서 서비스 66개",
     "SK텔레콤 한 곳에서만 SK플래닛이 맡은 서비스 11개"),
    ("③ 도메인층", f"앱스토어 · 인증서 공개 기록 · 사업 단어 추측으로 호스트 후보 {N_HOSTS}개",
     "SK플래닛 명의 인증서는 방침 없이 이 층에 바로 닿는다(점선)"),
    ("④ 서버층", f"공개 DNS로 해석 {N_RESOLV}개 · 인증서·도메인 등록인·IP 등록 정보로 SK플래닛 대역 {len(_B['bands'])}개",
     f"SK플래닛 대역 안의 것만 남긴다: A {GRADES['A']} · B {GRADES['B']} · C {GRADES['C']}(이름 형제)"),
]


def render(mask: bool) -> str:
    e = html.escape
    pick = (lambda v: v[1]) if mask else (lambda v: v[0])
    svg = []
    # 판(아래부터 그려 위 판이 덮게)
    for li in reversed(range(4)):
        pts = [P(li, 0, 0), P(li, PW, 0), P(li, PW, PD), P(li, 0, PD)]
        svg.append(f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="{C["plane"]}" fill-opacity="0.92" '
                   f'stroke="#cfccc4" stroke-width="1.5"/>')
        lx, ly = P(li, 0, PD)
        svg.append(f'<text x="{lx + 10:.0f}" y="{ly - 12:.0f}" font-size="18" font-weight="800" fill="{C["muted"]}">{e(LAYERS[li][0])}</text>')
    # 대역 A 영역(서버층)
    ua = [c["u"] for c in CHAINS if c["band"] == "A"]
    a0, a1 = min(ua) - 70, max(ua) + 70
    pts = [P(3, a0, 50), P(3, a1, 50), P(3, a1, 165), P(3, a0, 165)]
    svg.append(f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="#eb6834" fill-opacity="0.08" '
               f'stroke="#eb6834" stroke-dasharray="7 5" stroke-width="2"/>')
    bx, by = P(3, a0 + 8, 165)
    by += 34  # 대역 영역 아래쪽에 적어 노드 글자와 겹치지 않게 한다
    seeds = _B["bands"].get("211.188.213.0/24", {}).get("seed_hosts", {})
    seed_txt = " · ".join(f"{h.split('.')[0]}({'+'.join(SEED_KO.get(k, k) for k in ks)})" for h, ks in list(seeds.items())[:3])
    band_label = f"SK플래닛 대역 211.188.213.0/24 — 근거: {seed_txt}" if seeds else "같은 /24: 211.188.213.0/24 (SKT INFRA)"
    svg.append(f'<text x="{bx:.0f}" y="{by - 8:.0f}" font-size="14" font-weight="800" fill="#b84a1e">{e(band_label)}</text>')
    # 방침 관계층: 원청들 → SK플래닛(역방향)
    hub = P(0, 640, 150)
    others = [(160, 30), (300, 20), (370, 55), (560, 25), (760, 30), (880, 20), (960, 55), (1090, 30), (1150, 80), (200, 85), (640, 45)]
    for u, v in others:
        x, y = P(0, u, v)
        svg.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{hub[0]:.0f}" y2="{hub[1]:.0f}" stroke="#cfccc4" stroke-width="1.2" marker-end="url(#ag)"/>')
        svg.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="#d9d7d0"/>')
    lx, ly = P(0, 1090, 30)
    svg.append(f'<text x="{lx + 12:.0f}" y="{ly + 5:.0f}" font-size="13" fill="{C["muted"]}">현대백화점·홈플러스·삼성전자·KT 등</text>')
    orgs = {"밀알복지재단": P(0, 250, 70), "SK텔레콤": P(0, 470, 95)}
    for name, (x, y) in orgs.items():
        svg.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{hub[0]:.0f}" y2="{hub[1]:.0f}" stroke="{C["ink"]}" stroke-width="2" marker-end="url(#ak)"/>')
        svg.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="9" fill="#ffffff" stroke="{C["ink"]}" stroke-width="2.5"/>')
        svg.append(f'<text x="{x:.0f}" y="{y - 16:.0f}" text-anchor="middle" font-size="15" font-weight="800" fill="{C["ink"]}">{e(name)}</text>')
    mx, my = P(0, 340, 100)
    svg.append(f'<text x="{mx:.0f}" y="{my + 26:.0f}" font-size="13" fill="{C["muted"]}">방침: "수탁자 SK플래닛"</text>')
    # 인증서 공개 기록 노드(방침 아님)
    cert = P(0, 1080, 175)
    # 세로 사슬
    for c in CHAINS:
        col = C[c["vk"]]
        pts = []
        if c["svc"]:
            s = P(1, c["u"], 110)
            svg.append(f'<path d="M{hub[0]:.0f},{hub[1]:.0f} L{s[0]:.0f},{s[1]:.0f}" stroke="{col}" stroke-width="2.5" fill="none" marker-end="url(#a_{c["vk"]})"/>')
            pts.append(("svc", s, c["svc"]))
        d = P(2, c["u"], 110)
        start = pts[-1][1] if pts else cert
        dash = '' if pts else ' stroke-dasharray="9 6"'
        svg.append(f'<path d="M{start[0]:.0f},{start[1]:.0f} L{d[0]:.0f},{d[1]:.0f}" stroke="{col}" stroke-width="2.5" fill="none"{dash} marker-end="url(#a_{c["vk"]})"/>')
        pts.append(("dom", d, pick(c["dom"])))
        r = P(3, c["u"], 110)
        svg.append(f'<path d="M{d[0]:.0f},{d[1]:.0f} L{r[0]:.0f},{r[1]:.0f}" stroke="{col}" stroke-width="2.5" fill="none" marker-end="url(#a_{c["vk"]})"/>')
        tag = grade_tag(c["dom"][0])
        pts.append(("srv", r, pick(c["srv"]) + (f"  [{tag}]" if tag else "")))
        for kind, (x, y), label in pts:
            svg.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="8" fill="{col}" stroke="#fff" stroke-width="2"/>')
            fam = 'font-family="SF Mono, Menlo, monospace" font-size="13"' if kind != "svc" else 'font-size="14.5" font-weight="700"'
            main, _, tag = label.partition("  [")
            svg.append(f'<text x="{x + 13:.0f}" y="{y + 5:.0f}" {fam} fill="{C["ink"]}" paint-order="stroke" stroke="#fff" stroke-width="4">{e(main)}</text>')
            if tag:
                svg.append(f'<text x="{x + 13:.0f}" y="{y + 24:.0f}" font-size="12.5" font-weight="800" fill="#1d5fae" '
                           f'paint-order="stroke" stroke="#fff" stroke-width="4">{e(tag.rstrip("]"))}</text>')
    svg.append(f'<rect x="{cert[0] - 9:.0f}" y="{cert[1] - 9:.0f}" width="18" height="18" rx="3" fill="{C["found"]}"/>')
    svg.append(f'<text x="{cert[0] + 14:.0f}" y="{cert[1] + 5:.0f}" font-size="14" font-weight="800" fill="#b84a1e" paint-order="stroke" stroke="#fff" stroke-width="4">SK플래닛 명의 인증서 공개 기록</text>')
    # SK플래닛 허브(맨 위에)
    svg.append(f'<circle cx="{hub[0]:.0f}" cy="{hub[1]:.0f}" r="22" fill="#0b2a4f"/>')
    svg.append(f'<text x="{hub[0]:.0f}" y="{hub[1] + 48:.0f}" text-anchor="middle" font-size="19" font-weight="800" fill="#0b2a4f" paint-order="stroke" stroke="#fff" stroke-width="5">SK플래닛 (원청 21곳이 가리킴)</text>')
    # 오른쪽 설명
    side = []
    for li, (title, a, b) in enumerate(LAYERS):
        y = LAYER_Y[li] + 20
        side.append(f'<div class="side" style="top:{y}px"><div class="st">{e(title)}</div><div class="sa">{e(a)}</div><div class="sb">{e(b)}</div></div>')
    verdicts = [("known", "이미 관리 중"), ("match", "방침과 기술 기록이 맞음"), ("candidate", "후보 · 내부 대조"), ("found", "몰랐던 자산(확인)")]
    leg = "".join(f'<span><i style="background:{C[k]}"></i>{e(t)}</span>' for k, t in verdicts)
    ver = "공개 자료 기반"
    markers = "".join(f'<marker id="a_{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
                      f'<path d="M0,0 L10,5 L0,10 z" fill="{C[k]}"/></marker>' for k in ("known", "match", "candidate", "found"))
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>층으로 쌓아 찾아가기 — SK플래닛 사례</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#f4f3ef;font-family:"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;color:#0b0b0b}}
.viz-root{{position:relative;width:{W}px;height:{H}px}}
h1{{position:absolute;left:40px;top:26px;font-size:34px;font-weight:800;letter-spacing:-.5px}}
.sub{{position:absolute;left:40px;top:74px;font-size:17px;color:#52514e;line-height:1.5;width:1250px}}
.rev{{position:absolute;left:40px;top:120px;width:1250px;background:#fff;border:1px solid #e2e0da;border-left:6px solid #2a78d6;border-radius:12px;padding:12px 18px;font-size:15.5px;line-height:1.55;color:#3a3936}}
.rev b{{color:#0b0b0b}}
.ver{{position:absolute;right:40px;top:32px;font-size:15px;font-weight:800;padding:6px 12px;border-radius:8px;background:#e8f0fb;color:#1d5fae}}
svg{{position:absolute;left:0;top:0}}
.side{{position:absolute;left:1480px;width:390px}}
.st{{font-size:19px;font-weight:800}}
.sa{{margin-top:6px;font-size:15px;color:#52514e;line-height:1.5}}
.sb{{margin-top:6px;font-size:15px;color:#0b0b0b;font-weight:700;line-height:1.5}}
.legend{{position:absolute;left:40px;bottom:58px;display:flex;gap:24px;font-size:15px;color:#52514e;align-items:center}}
.legend i{{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px}}
.legend .dash{{display:inline-block;width:34px;border-top:2.5px dashed #eb6834;margin-right:6px;vertical-align:middle}}
.result{{position:absolute;left:1480px;top:1290px;width:380px;font-size:16px;font-weight:800;color:#b84a1e;line-height:1.5}}
.foot{{position:absolute;left:40px;bottom:22px;font-size:13px;color:#7a7873}}
</style></head><body><div class="viz-root">
<h1>층으로 쌓아 찾아가기 — 관계에서 서버까지 (SK플래닛 사례)</h1>
<div class="sub">위 판에서 아래 판으로 내려갈수록 자료 출처가 바뀌고 대상이 좁혀진다. 색 있는 세로선 하나가 실제 사례 하나다.</div>
<div class="rev"><b>역방향 조회란?</b> 방침에는 "우리가 <b>누구에게</b> 맡기는지"만 적힌다. 그래서 SK플래닛 방침으로는 "누가 SK플래닛에 맡기는지"를 알 수 없다.
남의 방침 수백 개를 모아 <b>수탁자 칸에 SK플래닛이 적힌 곳</b>을 찾으면 화살표를 거꾸로 읽은 것이 된다. 맨 위 판에서 회색 화살표들이 SK플래닛으로 모이는 부분이다.</div>
<div class="ver">{e(ver)}</div>
<svg width="{W}" height="{H}"><defs>
<marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#cfccc4"/></marker>
<marker id="ak" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#3a3936"/></marker>
{markers}</defs>{''.join(svg)}</svg>
{''.join(side)}
<div class="result">⑤ 결과: 몰랐던 자산 1건(rbt.nate.com, 사용자 확인). B {GRADES['B']}·C {GRADES['C']}는 내부 대조 대기. 예: nuguadmin-download(C·CDN 뒤)</div>
<div class="legend">{leg}<span><b class="dash"></b>방침 없이 인증서로 바로 도메인층</span></div>
<div class="foot">공개 자료만 사용(개인정보처리방침, 앱스토어, 인증서 공개 로그, 공개 DNS, KRNIC). 대상 서버에 스캔하지 않음. 판정은 공개 근거 기준이며 운영 주체 확정은 내부 자산대장 대조로 한다.</div>
</div></body></html>"""


def shoot(html_path: Path, png_path: Path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        pg.goto(html_path.as_uri())
        pg.wait_for_timeout(400)
        pg.locator(".viz-root").screenshot(path=str(png_path))
        b.close()


if __name__ == "__main__":
    out = REPO / "docs/overview/skplanet-stack.html"
    out.write_text(render(False), encoding="utf-8")
    shoot(out, out.with_suffix(".png"))
    print("ok")

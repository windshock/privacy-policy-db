"""SK플래닛 사례 그림. 실행: python3 scripts/overview/make_chain.py → docs/overview/skplanet-chain.{html,png}

공개 자료만으로 만든 그림이라 호스트·대역을 그대로 싣는다(2026-12-15 사용자 결정).
"""
import html
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

COLS = [  # (x, 폭, 제목)
    (30, 250, "① 원청 방침 · 위탁 관계"),
    (380, 210, "② 역방향 조회"),
    (680, 230, "③ 서비스"),
    (980, 330, "④ 도메인"),
    (1380, 280, "⑤ 서버 · IP 대역"),
    (1730, 250, "⑥ 판정"),
]

# 실제 값(real)과 공개용 가림 값(mask)
CHAINS = [
    {"org": "밀알복지재단 방침", "rel": "위탁: OK캐쉬백 포인트 기부금 영수증·연말정산 자료 처리", "kind": "policy",
     "svc": "OK캐쉬백 기부", "dom": ("www.okcashbag.com", "www.okcashbag.com"), "dom_how": "앱스토어 개발사 = SK플래닛",
     "srv": ("203.235.201.0/24", "SK플래닛 사용 대역"), "srv_how": ("WHOIS 망 이름 SYRUP-KR(SK플래닛)", "WHOIS에 SK플래닛 사용 대역"), "band": None,
     "verdict": "자사 자산 · 이미 관리 중", "vk": "known"},
    {"org": "SK텔레콤 방침", "rel": "위탁: 문자매니저 서비스 운영, 인프라 유지보수", "kind": "policy",
     "svc": "문자매니저", "dom": ("msgmgr.tworld.co.kr", "(SKT 도메인) 문자매니저 호스트"), "dom_how": "SK플래닛 명의 OV 인증서",
     "srv": ("211.188.213.70", "SKT INFRA 대역 A"), "srv_how": "공개 DNS · KRNIC", "band": "A",
     "verdict": "SKT 명의 · SK플래닛 운영\n(방침과 인증서가 일치)", "vk": "match"},
    {"org": "SK텔레콤 방침", "rel": "위탁: V 컬러링 서비스 운영, 시스템·인프라 개발", "kind": "policy",
     "svc": "V컬러링", "dom": ("vcoloring.com", "(V컬러링 도메인)"), "dom_how": "앱스토어 공식 앱",
     "srv": ("211.188.213.58", "SKT INFRA 대역 A"), "srv_how": "공개 DNS · KRNIC", "band": "A",
     "verdict": "같은 대역 = SK플래닛\n운영 구역 정황", "vk": "match"},
    {"org": "SK텔레콤 방침", "rel": "위탁: 행복커뮤니티 서비스 서버 운용", "kind": "policy",
     "svc": "행복커뮤니티 (AI 돌봄)", "dom": ("nuguadmin.happyconnect.co.kr", "(협력기관 도메인) 관리 서버"),
     "dom_how": "사업 단어로 이름 추측 + DNS", "srv": ("211.188.213.111", "SKT INFRA 대역 A"),
     "srv_how": ("AIR 진입점(.114)과 같은 /24", "이미 아는 진입점과 같은 /24"), "band": "A",
     "verdict": "협력기관 도메인의\n관리 서버 후보 → 내부 대조", "vk": "candidate"},
    {"org": "방침 근거 없음", "rel": "", "kind": "none",
     "svc": "(서비스 불명 · 이름상 컬러링 추정)", "dom": ("rbt.nate.com", "(타사 도메인) 호스트"), "dom_how": "SK플래닛 명의 인증서 검색\n(2019~2026 매년 갱신)",
     "srv": ("211.234.244.0/23", "SKT INFRA 대역 B"), "srv_how": "공개 DNS · KRNIC", "band": None,
     "verdict": "몰랐던 자산\n(사용자 확인)", "vk": "found"},
]

ROW0, ROWH, BOXH = 150, 150, 104


def render(mask: bool) -> str:
    pick = (lambda v: v[1]) if mask else (lambda v: v[0])
    e = html.escape
    parts, paths = [], []
    W, H = 2010, ROW0 + ROWH * len(CHAINS) + 210
    for x, w, t in COLS:
        parts.append(f'<div class="colh" style="left:{x}px;width:{w}px">{e(t)}</div>')
    # 역방향 조회 허브(SK플래닛) 노드: 정책 사슬 1~4행을 세로로 덮는다
    hx, hw = COLS[1][0], COLS[1][1]
    hy, hh = ROW0, ROWH * 3 + BOXH
    parts.append(f'<div class="hub" style="left:{hx}px;top:{hy}px;width:{hw}px;height:{hh}px">'
                 f'<div class="hubt">SK플래닛</div><div class="hubs">모든 방침에서<br>수탁자·제공받는 자로<br>나오는 곳을 모음</div>'
                 f'<div class="hubn">원청 21곳</div></div>')
    # 그 밖의 원청(묶음)
    oy = ROW0 + ROWH * len(CHAINS) + 10
    parts.append(f'<div class="node more" style="left:{COLS[0][0]}px;top:{oy}px;width:{COLS[0][1]}px;height:70px">'
                 f'현대백화점·홈플러스·삼성전자·KT·11번가 등 <b>17곳 더</b></div>')
    paths.append(f'<path class="e faint" d="M{COLS[0][0]+COLS[0][1]},{oy+35} C{hx-60},{oy+35} {hx-60},{hy+hh-30} {hx},{hy+hh-30}"/>')
    # 대역 A 묶음 표시
    band_rows = [i for i, c in enumerate(CHAINS) if c["band"] == "A"]
    if band_rows:
        by = ROW0 + ROWH * band_rows[0] - 12
        bh = ROWH * (band_rows[-1] - band_rows[0]) + BOXH + 24
        label = "같은 /24: SKT INFRA 대역 A" if mask else "같은 /24: 211.188.213.0/24 (SKT INFRA)"
        parts.append(f'<div class="band" style="left:{COLS[4][0]-14}px;top:{by}px;width:{COLS[4][1]+28}px;height:{bh}px">'
                     f'<span>{e(label)}</span></div>')
    for i, c in enumerate(CHAINS):
        y = ROW0 + ROWH * i
        mid = y + BOXH / 2
        x0, w0 = COLS[0][0], COLS[0][1]
        cls = "node dashed" if c["kind"] == "none" else "node"
        rel = f'<div class="rel">{e(c["rel"])}</div>' if c["rel"] else '<div class="rel muted">방침에는 없고 기술 기록에서만 나옴</div>'
        parts.append(f'<div class="{cls}" style="left:{x0}px;top:{y}px;width:{w0}px;height:{BOXH}px"><div class="nt">{e(c["org"])}</div>{rel}</div>')
        if c["kind"] == "policy":
            paths.append(f'<path class="e" d="M{x0+w0},{mid} C{hx-50},{mid} {hx-50},{mid} {hx},{mid}"/>')
            paths.append(f'<path class="e" d="M{hx+hw},{mid} L{COLS[2][0]},{mid}"/>')
        else:
            # 방침을 건너뛰고 인증서 검색으로 바로 도메인에 닿는다
            paths.append(f'<path class="e dash" d="M{x0+w0},{mid} C{COLS[2][0]},{mid} {COLS[2][0]+40},{mid} {COLS[3][0]},{mid}"/>')
        x2, w2 = COLS[2][0], COLS[2][1]
        parts.append(f'<div class="node svc" style="left:{x2}px;top:{y}px;width:{w2}px;height:{BOXH}px"><div class="nt">{e(c["svc"])}</div>'
                     f'<div class="how">{"방침의 서비스 열·업무" if c["kind"]=="policy" else ""}</div></div>')
        x3, w3 = COLS[3][0], COLS[3][1]
        if c["kind"] == "policy":
            paths.append(f'<path class="e" d="M{x2+w2},{mid} L{x3},{mid}"/>')
        parts.append(f'<div class="node dom" style="left:{x3}px;top:{y}px;width:{w3}px;height:{BOXH}px"><div class="nt mono">{e(pick(c["dom"]))}</div>'
                     f'<div class="how">{e(c["dom_how"]).replace(chr(10), "<br>")}</div></div>')
        x4, w4 = COLS[4][0], COLS[4][1]
        paths.append(f'<path class="e" d="M{x3+w3},{mid} L{x4},{mid}"/>')
        parts.append(f'<div class="node srv" style="left:{x4}px;top:{y}px;width:{w4}px;height:{BOXH}px"><div class="nt mono">{e(pick(c["srv"]))}</div>'
                     f'<div class="how">{e(pick(c["srv_how"]) if isinstance(c["srv_how"], tuple) else c["srv_how"])}</div></div>')
        x5, w5 = COLS[5][0], COLS[5][1]
        paths.append(f'<path class="e" d="M{x4+w4},{mid} L{x5},{mid}"/>')
        parts.append(f'<div class="node verdict {c["vk"]}" style="left:{x5}px;top:{y}px;width:{w5}px;height:{BOXH}px">'
                     f'{e(c["verdict"]).replace(chr(10), "<br>")}</div>')
    ver = "공개 자료 기반"
    legend = ('<div class="legend"><span><i class="l solid"></i>방침 근거로 이어짐</span>'
              '<span><i class="l dash"></i>방침 없이 기술 기록(인증서)으로 닿음</span>'
              '<span><i class="sw known"></i>이미 관리 중</span><span><i class="sw match"></i>방침과 기술 기록이 서로 맞음</span>'
              '<span><i class="sw candidate"></i>후보 · 내부 대조 필요</span><span><i class="sw found"></i>몰랐던 자산</span></div>')
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>관계에서 서버까지 — SK플래닛 사례</title>
<style>
.viz-root{{--surface-0:#f4f3ef;--surface-1:#fcfcfb;--border:#d9d7d0;--text-primary:#0b0b0b;--text-secondary:#52514e;--text-muted:#7a7873;
--series-1:#2a78d6;--series-2:#eb6834;--series-3:#1baf7a;--series-4:#eda100;}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--surface-0);font-family:"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;color:var(--text-primary)}}
.viz-root{{position:relative;width:{W}px;height:{H}px;padding:0}}
h1{{position:absolute;left:30px;top:24px;font-size:34px;font-weight:800;letter-spacing:-.5px}}
.sub{{position:absolute;left:30px;top:72px;font-size:17px;color:var(--text-secondary)}}
.ver{{position:absolute;right:30px;top:30px;font-size:15px;font-weight:800;padding:6px 12px;border-radius:8px;background:#e8f0fb;color:#1d5fae}}
.colh{{position:absolute;top:116px;font-size:16px;font-weight:800;color:var(--text-secondary)}}
.node{{position:absolute;background:var(--surface-1);border:1.5px solid var(--border);border-radius:12px;padding:12px 14px;font-size:15px;line-height:1.4;z-index:2}}
.node.dashed{{border-style:dashed;background:transparent}}
.nt{{font-size:17px;font-weight:800}}
.mono{{font-family:"SF Mono",Menlo,monospace;font-size:15.5px;word-break:break-all}}
.rel{{margin-top:6px;font-size:14px;color:var(--series-1);font-weight:700}}
.rel.muted{{color:var(--text-muted);font-weight:600}}
.how{{margin-top:6px;font-size:13.5px;color:var(--text-secondary)}}
.more{{display:block;font-size:14.5px;color:var(--text-secondary);background:transparent;border-style:dotted}}
.hub{{position:absolute;z-index:2;background:#0b2a4f;color:#fff;border-radius:16px;padding:20px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}}
.hubt{{font-size:28px;font-weight:800}}.hubs{{margin-top:12px;font-size:15px;line-height:1.5;color:#cfe0f5}}.hubn{{margin-top:14px;font-size:18px;font-weight:800;color:#fff;background:#2a78d6;border-radius:8px;padding:4px 12px}}
.band{{position:absolute;z-index:1;border:2px dashed var(--series-2);border-radius:16px;background:rgba(235,104,52,.06)}}
.band span{{position:absolute;top:-12px;left:14px;background:var(--surface-0);padding:0 8px;font-size:14px;font-weight:800;color:#b84a1e}}
.verdict{{display:flex;align-items:center;font-weight:800;font-size:15.5px;border-left-width:6px}}
.verdict.known{{border-left-color:var(--series-1)}}.verdict.match{{border-left-color:var(--series-3)}}
.verdict.candidate{{border-left-color:var(--series-4)}}.verdict.found{{border-left-color:var(--series-2);background:#fdf0e9}}
svg{{position:absolute;left:0;top:0;z-index:0}}
.e{{fill:none;stroke:#8a8880;stroke-width:2;marker-end:url(#arr)}}
.e.dash{{stroke:var(--series-2);stroke-dasharray:7 5;marker-end:url(#arro)}}
.e.faint{{stroke:#c3c1b9;stroke-dasharray:3 4}}
.legend{{position:absolute;left:30px;bottom:56px;display:flex;gap:26px;font-size:14.5px;color:var(--text-secondary);align-items:center}}
.legend .l{{display:inline-block;width:34px;height:0;border-top:2px solid #8a8880;vertical-align:middle;margin-right:6px}}
.legend .l.dash{{border-top:2px dashed var(--series-2)}}
.legend .sw{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
.sw.known{{background:var(--series-1)}}.sw.match{{background:var(--series-3)}}.sw.candidate{{background:var(--series-4)}}.sw.found{{background:var(--series-2)}}
.foot{{position:absolute;left:30px;bottom:20px;font-size:13px;color:var(--text-muted)}}
</style></head><body><div class="viz-root">
<h1>관계에서 서버까지 — 개인정보처리방침을 거꾸로 따라가기 (SK플래닛 사례)</h1>
<div class="sub">각 줄이 실제 사례 하나. 남의 방침에 적힌 위탁 관계 → SK플래닛으로 모아 보기 → 서비스 → 도메인 → 서버 → 판정</div>
<div class="ver">{e(ver)}</div>
<svg width="{W}" height="{H}"><defs>
<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#8a8880"/></marker>
<marker id="arro" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#eb6834"/></marker>
</defs>{''.join(paths)}</svg>
{''.join(parts)}
{legend}
<div class="foot">공개 자료만 사용(개인정보처리방침, 앱스토어, 인증서 공개 로그, 공개 DNS, KRNIC). 대상 서버에 스캔하지 않음. 판정은 공개 근거 기준이며 운영 주체 확정은 내부 자산대장 대조로 한다.</div>
</div></body></html>"""


def shoot(html_path: Path, png_path: Path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 2010, "height": 1200}, device_scale_factor=2)
        pg.goto(html_path.as_uri())
        pg.wait_for_timeout(400)
        pg.locator(".viz-root").screenshot(path=str(png_path))
        b.close()


if __name__ == "__main__":
    out = REPO / "docs/overview/skplanet-chain.html"
    out.write_text(render(False), encoding="utf-8")
    shoot(out, out.with_suffix(".png"))
    print("ok")

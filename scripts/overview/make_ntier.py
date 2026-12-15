"""N차 위탁 그래프: 원청 → SK플래닛 → 재수탁(원청 방침에 적힘) / SK플래닛의 수탁자 → 그 수탁자의 수탁자.

선 종류가 근거 강도다(PLAN.md 세 그래프 구분).
- 개인정보 흐름(실선): 원청 방침이 "수탁자 SK플래닛 → 재수탁자 X"를 함께 적은 경로
- 기업 관계(점선): 각자의 방침을 이어 붙인 경로(같은 데이터가 흐른다는 보장은 없음)

실행: python3 scripts/overview/make_ntier.py → docs/overview/skplanet-ntier.{html,png}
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
from ppdb.query import latest_captures  # noqa: E402

AS_OF = "2026-12-15"
S = "org:SK플래닛"
HOP2_PER_NODE = 6
# 추출 잡음(항목명·문장 조각)으로 보이는 이름. 추출기 개선은 P0에서 한다.
NOISE = re.compile(r"^[\(\[]|수집하는|이용기간|처리방법|정보항목|파일의명칭|사용자정보|기업집단|위탁받는자|위탁업무|재수탁회사없음|"
                   r"재위탁|삭제|생략|처리광고|피해구제|행태정보|수집목적|보유기간|^\W|https?|^구$|\(구", re.I)


def ok(name):
    return bool(name) and len(name) >= 2 and not NOISE.search(name)


def build():
    conn = sqlite3.connect(ROOT / "data/db/policy.sqlite")
    conn.row_factory = sqlite3.Row
    latest = latest_captures(conn, AS_OF)
    rows = [r for r in conn.execute("SELECT capture_id, from_org_id, to_org_id, kind, task, origin_detail FROM claim "
                                    "WHERE origin = 'extractor'") if r["capture_id"] in latest]
    have = {r[0] for r in conn.execute("SELECT DISTINCT org_id FROM capture WHERE status = 'ok' AND method != 'legacy'")}
    name = lambda oid: oid[4:]
    principals = defaultdict(set)
    proven = defaultdict(set)       # 재수탁자 -> {원청}
    trustees = set()                # SK플래닛 방침의 수탁자
    hop2 = defaultdict(set)         # 수탁자 -> {그 수탁자의 수탁자}
    for r in rows:
        d = json.loads(r["origin_detail"]) if (r["origin_detail"] or "").startswith("{") else {}
        if r["to_org_id"] == S and r["from_org_id"] != S:
            principals[name(r["from_org_id"])].add(r["kind"])
        parent = d.get("parent") or ""
        if r["kind"] == "sub_outsourcing" and re.search(r"SK\s*플래닛|에스케이플래닛", parent) and r["to_org_id"] != S:
            if ok(name(r["to_org_id"])):
                proven[name(r["to_org_id"])].add(name(r["from_org_id"]))
        if r["from_org_id"] == S and r["kind"] in ("outsourcing", "sub_outsourcing") and ok(name(r["to_org_id"])):
            trustees.add(name(r["to_org_id"]))
    for t in trustees:
        if f"org:{t}" not in have:
            continue
        for r in rows:
            if r["from_org_id"] == f"org:{t}" and r["kind"] in ("outsourcing", "sub_outsourcing") and ok(name(r["to_org_id"])):
                hop2[t].add(name(r["to_org_id"]))
    # 2차는 여러 1차 수탁자에 공통으로 걸린 곳을 먼저 보여 준다(공통 의존)
    common = defaultdict(int)
    for t, xs in hop2.items():
        for x in xs:
            common[x] += 1
    hop2_shown = {t: sorted(xs, key=lambda x: (-common[x], x))[:HOP2_PER_NODE] for t, xs in hop2.items() if xs}
    return principals, proven, trustees, hop2, hop2_shown, common, have


def render(principals, proven, trustees, hop2, hop2_shown, common, have):
    e = html.escape
    RH = 25
    X = {0: 40, 1: 380, 2: 640, 3: 1150}
    Wd = {0: 260, 1: 170, 2: 360, 3: 330}
    top = 300
    col0 = sorted(principals, key=lambda o: (o != "SK텔레콤", o))
    both = sorted(set(proven) & trustees)
    only_proven = sorted(set(proven) - trustees)
    only_tr = sorted(trustees - set(proven), key=lambda t: (-len(hop2.get(t, ())), t))
    col2 = [("p", x) for x in only_proven] + [("b", x) for x in both] + [("t", x) for x in only_tr]
    col3 = []
    seen = set()
    for _, t in col2:
        for x in hop2_shown.get(t, []):
            if x not in seen:
                seen.add(x)
                col3.append(x)
    n_rows = max(len(col0), len(col2), len(col3))
    H = top + n_rows * RH + 170
    W = 1530
    pos = {}
    for i, o in enumerate(col0):
        pos[("0", o)] = (X[0], top + (n_rows - len(col0)) * RH / 2 + i * RH)
    hub_y = top + n_rows * RH / 2
    for i, (_, x) in enumerate(col2):
        pos[("2", x)] = (X[2], top + (n_rows - len(col2)) * RH / 2 + i * RH)
    for i, x in enumerate(col3):
        pos[("3", x)] = (X[3], top + (n_rows - len(col3)) * RH / 2 + i * RH)
    paths, divs = [], []

    def curve(x1, y1, x2, y2, color, width, dash="", op=0.85):
        mx = (x1 + x2) / 2
        d = f' stroke-dasharray="{dash}"' if dash else ""
        paths.append(f'<path d="M{x1:.0f},{y1:.0f} C{mx:.0f},{y1:.0f} {mx:.0f},{y2:.0f} {x2:.0f},{y2:.0f}" fill="none" '
                     f'stroke="{color}" stroke-width="{width}" stroke-opacity="{op}"{d}/>')

    kind_txt = {"outsourcing": "위탁", "third_party_provision": "제공", "sub_outsourcing": "재위탁"}
    for o in col0:
        x, y = pos[("0", o)]
        ks = principals[o]
        col = "#6250d6" if ("third_party_provision" in ks and ks - {"third_party_provision"}) else (
            "#eb6834" if ks == {"third_party_provision"} else "#2a78d6")
        curve(x + Wd[0], y + 11, X[1], hub_y, col, 1.8)
        divs.append(f'<div class="nd" style="left:{x}px;top:{y}px;width:{Wd[0]}px"><b>{e(o)}</b>'
                    f'<span>{e("·".join(sorted(kind_txt.get(k, k) for k in ks)))}</span></div>')
    divs.append(f'<div class="hub" style="left:{X[1]}px;top:{hub_y - 70}px;width:{Wd[1]}px;height:140px">SK플래닛'
                f'<small>원청 {len(col0)}곳</small><small>수탁자 {len(trustees)}곳</small></div>')
    for kind, x in col2:
        px, py = pos[("2", x)]
        if kind in ("p", "b"):
            curve(X[1] + Wd[1], hub_y, px, py + 11, "#eb6834", 2.2)
        if kind in ("t", "b"):
            curve(X[1] + Wd[1], hub_y, px, py + 11, "#8a8880", 1.3, "5 4", 0.7)
        tag = {"p": f"재수탁 · {', '.join(sorted(proven.get(x, ())))} 방침", "b": "재수탁 + 수탁", "t": "수탁"}[kind]
        pol = "" if f"org:{x}" in have else " nopol"
        divs.append(f'<div class="nd t {kind}{pol}" style="left:{px}px;top:{py}px;width:{Wd[2]}px">{e(x)}'
                    f'<span>{e(tag)}{" · 2차 " + str(len(hop2[x])) if hop2.get(x) else ""}</span></div>')
        for y2 in hop2_shown.get(x, []):
            qx, qy = pos[("3", y2)]
            curve(px + Wd[2], py + 11, qx, qy + 11, "#b9b7b0", 1.1, "5 4", 0.8)
    for x in col3:
        qx, qy = pos[("3", x)]
        label = x + (" (순환: SK플래닛에 되맡김)" if x == S[4:] else "")
        divs.append(f'<div class="nd h2" style="left:{qx}px;top:{qy}px;width:{Wd[3]}px">{e(label)}'
                    f'<span>{"1차 " + str(common[x]) + "곳이 맡김" if common[x] > 1 else ""}</span></div>')
    heads = [(0, "원청", "방침에 SK플래닛을 적은 곳"),
             (2, "1차: SK플래닛의 재수탁자·수탁자", "주황 실선 = 원청 방침에 적힌 재수탁(흐름 입증) · 회색 점선 = SK플래닛 자기 방침의 수탁자"),
             (3, "2차: 수탁자의 수탁자", f"1차 수탁자 자신의 방침(노드마다 최대 {HOP2_PER_NODE}곳, 공통 의존 먼저)")]
    for ci, t, s_ in heads:
        divs.append(f'<div class="colh" style="left:{X[ci]}px;width:{Wd[ci] + 120}px"><b>{e(t)}</b><span>{e(s_)}</span></div>')
    n_proven = len(proven)
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>N차 위탁 — SK플래닛 중심</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#f4f3ef;font-family:"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;color:#0b0b0b}}
.viz-root{{position:relative;width:{W}px;height:{H}px}}
h1{{position:absolute;left:40px;top:24px;font-size:32px;font-weight:800;letter-spacing:-.5px}}
.sub{{position:absolute;left:40px;top:70px;width:1450px;font-size:15.5px;color:#52514e;line-height:1.6}}
.sub b{{color:#0b0b0b}}
.legend{{position:absolute;left:40px;top:180px;font-size:14px;color:#52514e;line-height:1.9}}
.legend i{{display:inline-block;width:30px;border-top:2.5px solid;margin:0 6px 0 14px;vertical-align:middle}}
.legend i.d{{border-top-style:dashed}}
.colh{{position:absolute;top:{top - 52}px;font-size:16px}}.colh b{{display:block;font-weight:800}}.colh span{{font-size:12.5px;color:#7a7873}}
svg{{position:absolute;left:0;top:0}}
.nd{{position:absolute;height:21px;padding:0 8px;border-radius:6px;background:#fcfcfb;border:1px solid #dcdad3;font-size:13px;line-height:19px;
white-space:nowrap;overflow:hidden;text-overflow:ellipsis;display:flex;gap:8px;align-items:center}}
.nd span{{color:#7a7873;font-size:11.5px;margin-left:auto}}
.t.p,.t.b{{border-left:4px solid #eb6834;font-weight:700}}.t.t{{border-left:4px solid #b9b7b0}}
.t.nopol{{background:#f7f6f2;color:#52514e}}
.h2{{font-size:12.5px}}
.hub{{position:absolute;background:#0b2a4f;color:#fff;border-radius:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:22px;font-weight:800}}
.hub small{{font-size:12.5px;font-weight:600;color:#cfe0f5;margin-top:4px}}
.foot{{position:absolute;left:40px;bottom:22px;width:1450px;font-size:12.5px;color:#7a7873;line-height:1.6}}
</style></head><body><div class="viz-root">
<h1>N차 위탁 — SK플래닛을 중심으로 몇 단계까지 이어지나</h1>
<div class="sub">왼쪽 원청들이 SK플래닛에 맡기고(역방향 조회), SK플래닛은 다시 누군가에게 맡긴다. <b>주황 실선</b>은 원청(SK텔레콤) 방침이
"수탁자 SK플래닛 → 재수탁자"를 함께 적은 경로라 <b>원청의 개인정보가 그 재수탁자까지 간다는 근거</b>가 있다({n_proven}곳).
<b>회색 점선</b>은 각 회사의 방침을 이어 붙인 기업 관계라 같은 데이터가 흘러간다는 보장은 없다. 회색 바탕 노드는 자기 방침을 아직 못 구한 곳(그 너머는 비어 있음).</div>
<div class="legend"><i style="border-color:#2a78d6"></i>위탁 <i style="border-color:#eb6834"></i>제공 <i style="border-color:#6250d6"></i>둘 다
 <i style="border-color:#eb6834"></i>재수탁(원청 방침, 흐름 입증) <i class="d" style="border-color:#8a8880"></i>SK플래닛·수탁자 자신의 방침(기업 관계)</div>
<svg width="{W}" height="{H}">{''.join(paths)}</svg>
{''.join(divs)}
<div class="foot">데이터: {AS_OF} 기준 최신 방침 버전의 추출 주장. 이름이 항목명·문장 조각으로 보이는 추출 잡음은 그림에서 뺐다(추출기 개선은 PLAN P0).
2차는 1차 수탁자 중 자기 방침을 확보한 곳만 있다. 생성: python3 scripts/overview/make_ntier.py</div>
</div></body></html>""", W, H


def main():
    data = build()
    doc, w, h = render(*data)
    out = ROOT / "docs/overview/skplanet-ntier.html"
    out.write_text(doc, encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg.goto(out.as_uri())
        pg.wait_for_timeout(400)
        pg.locator(".viz-root").screenshot(path=str(out.with_suffix(".png")))
        b.close()
    principals, proven, trustees, hop2, hop2_shown, common, have = data
    print(len(principals), "principals,", len(proven), "proven re-trustees,", len(trustees), "trustees,",
          sum(len(v) for v in hop2_shown.values()), "hop2 edges shown")


if __name__ == "__main__":
    main()

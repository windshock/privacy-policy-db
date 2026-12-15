"""SK플래닛 중심 N차 위탁 네트워크(움직이는 HTML + 정지 이미지).

레거시 network_map_skplanet.html의 표현(업종별 원청 묶음, 어두운 화면, 숫자 카드, 꼬리 묶음 노드)을 가져오고,
현재 DB 데이터와 근거 구분을 얹었다.
- 원청 → SK플래닛: 위탁/제공/둘 다
- SK플래닛 → 재수탁자(주황 실선): 원청 방침이 "수탁자 SK플래닛 → 재수탁자"를 함께 적음 = 원청의 개인정보 흐름 입증
- SK플래닛 → 수탁자(회색 점선): SK플래닛 자기 방침 = SK플래닛 자기 고객 정보, 원청 데이터 흐름은 입증 안 됨
- 수탁자 → 2차(묶음 노드, 클릭하면 펼침): 수탁자 자신의 방침
선에 마우스를 올리면 근거(방침 URL·시행일·업무)가 보인다.

실행: python3 scripts/overview/make_network.py → docs/overview/skplanet-network.{html,png}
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
from ppdb.names import canonical_name  # noqa: E402
from ppdb.query import latest_captures  # noqa: E402

AS_OF = "2026-12-15"
S = "org:SK플래닛"
NOISE = re.compile(r"^[\(\[]|수집하는|이용기간|처리방법|정보항목|파일의명칭|사용자정보|기업집단|위탁받는자|위탁업무|재수탁회사없음|"
                   r"재위탁|삭제|생략|처리광고|피해구제|행태정보|수집목적|보유기간|^\W|https?|^구$|\(구", re.I)
SECTOR = {"finance": ("금융", "#b7791f"), "manufacturing": ("제조/유통", "#2f855a"), "technology": ("IT/기술", "#2568b8"),
          "telecom": ("통신", "#c05621"), "public": ("공공/기타", "#718096")}
HOP2_CAP = 12  # 1차 수탁자마다 2차 노드 상한(공통 의존 먼저). 나머지는 묶음 노드 설명에 숫자로
KIND = {"outsourcing": "위탁", "third_party_provision": "제공", "sub_outsourcing": "재위탁"}


def ok(n):
    return bool(n) and len(n) >= 2 and not NOISE.search(n)


def short(t, n=90):
    t = re.sub(r"\s+", " ", t or "").strip()
    return t if len(t) <= n else t[:n] + "…"


def build():
    conn = sqlite3.connect(ROOT / "data/db/policy.sqlite")
    conn.row_factory = sqlite3.Row
    latest = latest_captures(conn, AS_OF)
    cap = {r["capture_id"]: r for r in conn.execute("SELECT capture_id, source_url, effective_at FROM capture")}
    rows = [r for r in conn.execute("SELECT capture_id, from_org_id, to_org_id, kind, task, purpose, origin_detail FROM claim "
                                    "WHERE origin = 'extractor'") if r["capture_id"] in latest]
    have = {r[0] for r in conn.execute("SELECT DISTINCT org_id FROM capture WHERE status = 'ok' AND method != 'legacy'")}
    sector = {}
    for row in json.loads((ROOT / "data/domain-resolution/results.json").read_text(encoding="utf-8")):
        c = canonical_name(row.get("company"))
        if c:
            sector[c] = row.get("sector") or "public"
    nm = lambda oid: oid[4:]
    ev = lambda r: {"url": cap[r["capture_id"]]["source_url"], "eff": cap[r["capture_id"]]["effective_at"],
                    "task": short(r["task"] or r["purpose"])}
    principals = defaultdict(lambda: {"kinds": set(), "ev": []})
    proven = defaultdict(list)
    trustees = defaultdict(list)
    for r in rows:
        d = json.loads(r["origin_detail"]) if (r["origin_detail"] or "").startswith("{") else {}
        if r["to_org_id"] == S and r["from_org_id"] != S:
            p = principals[nm(r["from_org_id"])]
            p["kinds"].add(r["kind"])
            if len(p["ev"]) < 3:
                p["ev"].append(ev(r))
        if r["kind"] == "sub_outsourcing" and re.search(r"SK\s*플래닛|에스케이플래닛", d.get("parent") or "") \
                and r["to_org_id"] != S and ok(nm(r["to_org_id"])):
            proven[nm(r["to_org_id"])].append({**ev(r), "principal": nm(r["from_org_id"])})
        if r["from_org_id"] == S and r["kind"] in ("outsourcing", "sub_outsourcing") and ok(nm(r["to_org_id"])):
            trustees[nm(r["to_org_id"])].append(ev(r))
    hop2 = defaultdict(dict)
    for t in trustees:
        if f"org:{t}" not in have:
            continue
        for r in rows:
            if r["from_org_id"] == f"org:{t}" and r["kind"] in ("outsourcing", "sub_outsourcing") and ok(nm(r["to_org_id"])):
                hop2[t].setdefault(nm(r["to_org_id"]), ev(r))
    return principals, proven, trustees, hop2, have, sector


def graph(principals, proven, trustees, hop2, have, sector):
    nodes, edges = [], []
    tip = lambda lines: "\n".join(x for x in lines if x)

    def evtip(title, evs):
        out = [title]
        for e in evs[:3]:
            out.append(f"· {e['task']}" if e["task"] else "")
            out.append(f"  {e['url']} (시행 {e['eff'] or '미상'})")
        return tip(out)

    by_sector = defaultdict(list)
    for o in principals:
        by_sector[sector.get(o, "public")].append(o)
    for sec, orgs in by_sector.items():
        label, color = SECTOR.get(sec, SECTOR["public"])
        nodes.append({"id": f"S:{sec}", "label": f"{label}\n{len(orgs)}곳", "level": 0, "shape": "dot", "size": 22 + 2 * len(orgs),
                      "color": color, "font": {"color": "#ffffff", "size": 16}, "title": ", ".join(sorted(orgs))})
        for o in sorted(orgs):
            ks = principals[o]["kinds"]
            both = "third_party_provision" in ks and bool(ks - {"third_party_provision"})
            col = "#8b7cf6" if both else ("#e8794a" if ks == {"third_party_provision"} else "#3b82f6")
            kt = "·".join(sorted(KIND.get(k, k) for k in ks))
            nodes.append({"id": f"P:{o}", "label": o, "level": 1, "shape": "box", "color": "#1e3a5f",
                          "font": {"color": "#ffffff", "size": 13}, "title": f"원청 · {label} · {kt}"})
            edges.append({"from": f"S:{sec}", "to": f"P:{o}", "color": {"color": color, "opacity": 0.45}, "width": 1})
            edges.append({"from": f"P:{o}", "to": "SKP", "label": kt, "arrows": "to", "width": 2.4,
                          "color": {"color": col, "opacity": 0.9},
                          "title": evtip(f"{o} 방침: SK플래닛에 {kt}", principals[o]["ev"])})
    nodes.append({"id": "SKP", "label": f"SK플래닛\n원청 {len(principals)} · 수탁자 {len(trustees)}", "level": 2, "shape": "box",
                  "color": "#cf5a33", "font": {"color": "#ffffff", "size": 22}, "margin": 14,
                  "title": "역방향 조회의 중심. 원청이 맡기고, SK플래닛이 다시 맡긴다"})
    # 1차: 재수탁자(입증) / 2차가 있는 수탁자 / 나머지 수탁자는 묶음
    shown_tr = {t for t in trustees if t in proven or hop2.get(t)}
    rest = sorted(set(trustees) - shown_tr)
    for t in sorted(set(proven) | shown_tr):
        is_p, is_t = t in proven, t in trustees
        nodes.append({"id": f"T:{t}", "label": t, "level": 3, "shape": "box",
                      "color": "#9a3412" if is_p else ("#14532d" if f"org:{t}" in have else "#374151"),
                      "font": {"color": "#ffffff", "size": 13},
                      "title": tip([("재수탁자(원청 방침에 적힘)" if is_p else "") + (" · " if is_p and is_t else "") +
                                    ("SK플래닛의 수탁자(SK플래닛 방침)" if is_t else ""),
                                    "자기 방침 확보" if f"org:{t}" in have else "자기 방침 미확보"])})
        if is_p:
            evs = proven[t]
            edges.append({"from": "SKP", "to": f"T:{t}", "label": "재수탁", "arrows": "to", "width": 2.6,
                          "color": {"color": "#f97316", "opacity": 0.95}, "flow": True,
                          "title": evtip(f"{evs[0]['principal']} 방침: 수탁자 SK플래닛 → 재수탁자 {t} (원청 데이터 흐름 입증)", evs)})
        if is_t:
            edges.append({"from": "SKP", "to": f"T:{t}", "label": "수탁", "arrows": "to", "width": 1.4, "dashes": True,
                          "color": {"color": "#9ca3af", "opacity": 0.8},
                          "title": evtip(f"SK플래닛 방침: {t}에 위탁 (SK플래닛 자기 고객 정보)", trustees[t])})
    if rest:
        nodes.append({"id": "T:rest", "label": f"그 밖의 수탁자\n{len(rest)}곳 (클릭)", "level": 3, "shape": "database",
                      "color": "#8a6f3d", "font": {"color": "#ffffff", "size": 13}, "group_children": [f"R:{t}" for t in rest],
                      "title": ", ".join(rest)})
        edges.append({"from": "SKP", "to": "T:rest", "label": f"{len(rest)}곳", "arrows": "to", "dashes": True, "width": 2,
                      "color": {"color": "#8a6f3d", "opacity": 0.8}})
        for t in rest:
            nodes.append({"id": f"R:{t}", "label": t, "level": 4, "shape": "box", "hidden": True, "color": "#374151",
                          "font": {"color": "#ffffff", "size": 12}, "title": "SK플래닛의 수탁자 · 자기 방침 미확보"})
            edges.append({"from": "T:rest", "to": f"R:{t}", "hidden": True, "dashes": True, "arrows": "to",
                          "color": {"color": "#8a6f3d", "opacity": 0.6},
                          "title": evtip(f"SK플래닛 방침: {t}에 위탁", trustees[t])})
    # 2차: 수탁자마다 묶음 노드(클릭하면 펼침). 여러 1차가 공통으로 맡기는 곳은 하나의 노드로 합친다
    common = defaultdict(int)
    for t, xs in hop2.items():
        for x in xs:
            common[x] += 1
    seen = set()
    for t, xs in sorted(hop2.items()):
        if f"T:{t}" not in {n["id"] for n in nodes}:
            continue
        agg = f"A:{t}"
        kids = []
        for x, e in sorted(xs.items(), key=lambda kv: (-common[kv[0]], kv[0]))[:HOP2_CAP]:
            nid = f"H:{x}"
            kids.append(nid)
            if x not in seen:
                seen.add(x)
                label = x + (" ↺" if x == S[4:] else "")
                nodes.append({"id": nid, "label": label, "level": 5, "shape": "box", "hidden": True,
                              "color": "#1f2937" if common[x] == 1 else "#4c1d95", "font": {"color": "#e5e7eb", "size": 12},
                              "title": tip([f"2차 · 1차 {common[x]}곳이 맡김", "SK플래닛으로 되돌아오는 순환" if x == S[4:] else ""])})
            edges.append({"from": agg, "to": nid, "hidden": True, "dashes": True, "arrows": "to", "width": 1,
                          "color": {"color": "#6b7280", "opacity": 0.7},
                          "title": evtip(f"{t} 방침: {x}에 위탁(기업 관계)", [e])})
        more = len(xs) - len(kids)
        nodes.append({"id": agg, "label": f"▸ {t}의 수탁자 {len(xs)}곳", "level": 4, "shape": "box",
                      "shapeProperties": {"borderDashes": [4, 3]}, "borderWidth": 1.5,
                      "color": {"background": "#27272a", "border": "#a1a1aa"}, "font": {"color": "#ffffff", "size": 12}, "group_children": kids,
                      "title": f"{t} 자신의 방침에 나온 수탁자 {len(xs)}곳. 클릭하면 공통 의존이 큰 순서로 {len(kids)}곳을 펼친다"
                               + (f"(나머지 {more}곳은 DB 조회)" if more else "")})
        edges.append({"from": f"T:{t}", "to": agg, "arrows": "to", "dashes": True, "width": 1.2,
                      "color": {"color": "#6b7280", "opacity": 0.7}})
    metrics = {"원청": len(principals), "재수탁자(흐름 입증)": len(proven), "SK플래닛 수탁자": len(trustees),
               "2차까지 이어진 1차": len([t for t in hop2 if hop2[t]]), "공통 2차(2곳 이상)": sum(1 for v in common.values() if v > 1)}
    return nodes, edges, metrics


def page(nodes, edges, metrics):
    m = "".join(f'<div class="metric"><span>{html.escape(k)}</span><strong>{v}</strong></div>' for k, v in metrics.items())
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SK플래닛 중심 N차 위탁 네트워크</title>
<script src="../flow-map/vis-network.min.js"></script>
<style>
body{{margin:0;background:#111827;color:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Segoe UI",sans-serif;height:100vh;display:flex;flex-direction:column}}
header{{padding:16px 22px 12px;border-bottom:1px solid #263244;background:#0f172a}}
h1{{margin:0 0 8px;font-size:24px;font-weight:760}}
.subtitle{{margin:0;color:#a8b3c4;font-size:14px;line-height:1.55;max-width:1500px}}
.subtitle b{{color:#fff}}
.row{{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin-top:12px}}
.metrics{{display:flex;gap:8px;flex-wrap:wrap}}
.metric{{border:1px solid #2d3a4f;background:#151f33;border-radius:8px;padding:8px 11px;min-width:110px}}
.metric span{{display:block;color:#91a0b5;font-size:11px;margin-bottom:3px}}
.metric strong{{font-size:18px;font-variant-numeric:tabular-nums}}
.controls label{{margin-right:14px;font-size:13px;color:#dbe3ef;cursor:pointer}}
.controls button{{background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:5px 10px;font-size:12.5px;margin-right:6px;cursor:pointer}}
#network{{flex:1;min-height:700px;background:#111827}}
.legend{{position:absolute;right:18px;top:170px;z-index:2;background:rgba(15,23,42,.94);border:1px solid #2d3a4f;border-radius:8px;padding:10px 12px;color:#dbe3ef;font-size:12px;line-height:1.85}}
.legend b{{display:block;color:#fff;margin-bottom:4px}}
.legend i{{display:inline-block;width:26px;border-top:3px solid;margin-right:6px;vertical-align:middle}}
.legend i.d{{border-top-style:dashed}}
.legend s{{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px;vertical-align:-1px}}
</style></head><body>
<header>
<h1>SK플래닛 중심 N차 위탁 네트워크</h1>
<p class="subtitle">원청이 SK플래닛에 맡기고(역방향 조회), SK플래닛이 다시 맡긴다. <b>주황 실선 재수탁</b>은 원청 방침이 "수탁자 SK플래닛 → 재수탁자"를 함께 적은 경로라
원청의 개인정보가 거기까지 간다는 근거가 있다. <b>회색 점선 수탁</b>은 SK플래닛 자기 고객 정보의 위탁이고, 그 너머(2차)는 각 회사 자기 방침을 이어 붙인 기업 관계다.
묶음 노드(통, ▸ 점선 상자)를 클릭하면 펼쳐지고, 선에 마우스를 올리면 근거(방침 URL·시행일·업무)가 보인다. 데이터: {AS_OF} 최신 방침 버전.</p>
<div class="row"><div class="metrics">{m}</div>
<div class="controls"><label><input type="checkbox" id="flowOnly"> 흐름 입증만 보기</label>
<button id="expandAll">모두 펼치기</button><button id="collapseAll">모두 접기</button><button id="fit">화면 맞춤</button></div></div>
</header>
<div class="legend"><b>범례</b>
<i style="border-color:#3b82f6"></i>원청 → SK플래닛 위탁<br><i style="border-color:#e8794a"></i>원청 → SK플래닛 제공<br>
<i style="border-color:#8b7cf6"></i>위탁·제공 둘 다<br><i style="border-color:#f97316"></i>재수탁(원청 방침, 흐름 입증)<br>
<i class="d" style="border-color:#9ca3af"></i>SK플래닛 수탁(자기 고객 정보)<br><i class="d" style="border-color:#6b7280"></i>2차(수탁자 자신의 방침)<br>
<s style="background:#9a3412"></s>재수탁자 <s style="background:#14532d"></s>자기 방침 확보 <s style="background:#374151"></s>미확보<br>
<s style="background:#4c1d95"></s>2차 공통 의존(1차 2곳 이상) · ↺ SK플래닛으로 순환</div>
<div id="network"></div>
<script>
const NODES = {json.dumps(nodes, ensure_ascii=False)};
const EDGES = {json.dumps(edges, ensure_ascii=False)};
const nodes = new vis.DataSet(NODES.map(n => ({{...n, title: n.title ? (() => {{ const d = document.createElement('div'); d.style.whiteSpace='pre-line'; d.style.maxWidth='520px'; d.textContent = n.title; return d; }})() : undefined}})));
const edges = new vis.DataSet(EDGES.map((e, i) => ({{id: 'e' + i, ...e, title: e.title ? (() => {{ const d = document.createElement('div'); d.style.whiteSpace='pre-line'; d.style.maxWidth='560px'; d.textContent = e.title; return d; }})() : undefined}})));
const network = new vis.Network(document.getElementById('network'), {{nodes, edges}}, {{
  layout: {{hierarchical: {{enabled: true, direction: 'LR', sortMethod: 'directed', levelSeparation: 260, nodeSpacing: 40, treeSpacing: 70}}}},
  nodes: {{borderWidth: 1.2, margin: 8, widthConstraint: {{maximum: 190}}, shadow: {{enabled: true, color: 'rgba(0,0,0,.3)', size: 6}}}},
  edges: {{smooth: {{type: 'cubicBezier', forceDirection: 'horizontal', roundness: .4}},
           font: {{color: '#dbe3ef', size: 10, strokeColor: '#111827', strokeWidth: 3}}, arrows: {{to: {{enabled: true, scaleFactor: .6}}}}}},
  physics: false, interaction: {{hover: true, tooltipDelay: 80, navigationButtons: true}}
}});
const byId = Object.fromEntries(NODES.map(n => [n.id, n]));
function setKids(aggId, show) {{
  const kids = byId[aggId].group_children || [];
  nodes.update(kids.map(id => ({{id, hidden: !show}})));
  edges.update(edges.get({{filter: e => e.from === aggId}}).map(e => ({{id: e.id, hidden: !show}})));
}}
network.on('click', p => {{
  if (!p.nodes.length) return;
  const id = p.nodes[0];
  if (!byId[id] || !byId[id].group_children) return;
  const first = byId[id].group_children[0];
  setKids(id, nodes.get(first).hidden);
}});
document.getElementById('expandAll').onclick = () => NODES.filter(n => n.group_children).forEach(n => setKids(n.id, true));
document.getElementById('collapseAll').onclick = () => NODES.filter(n => n.group_children).forEach(n => setKids(n.id, false));
document.getElementById('fit').onclick = () => network.fit({{animation: true}});
document.getElementById('flowOnly').onchange = ev => {{
  const only = ev.target.checked;
  const keep = new Set(['SKP']);
  EDGES.forEach(e => {{ if (e.flow) keep.add(e.to); }});
  NODES.forEach(n => {{ if (n.id.startsWith('P:') || n.id.startsWith('S:')) keep.add(n.id); }});
  nodes.update(NODES.filter(n => !n.hidden).map(n => ({{id: n.id, hidden: only && !keep.has(n.id)}})));
  if (!only) document.getElementById('collapseAll').onclick();
  network.fit();
}};
network.once('afterDrawing', () => network.fit({{animation: false}}));
</script></body></html>"""


def main():
    data = build()
    nodes, edges, metrics = graph(*data)
    out = ROOT / "docs/overview/skplanet-network.html"
    out.write_text(page(nodes, edges, metrics), encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1800, "height": 1300}, device_scale_factor=2)
        pg.goto(out.as_uri())
        pg.wait_for_timeout(1500)
        pg.click("#expandAll")
        pg.wait_for_timeout(300)
        pg.click("#fit")
        pg.wait_for_timeout(1200)
        pg.screenshot(path=str(out.with_suffix(".png")))
        b.close()
    print(metrics)


if __name__ == "__main__":
    main()

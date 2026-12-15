"""관계 → 서비스 → 도메인 → IP 대역 탐색기(움직이는 HTML + 정지 이미지 2장).

층별 그림(make_layers.py)과 같은 데이터를 쓰고, N차 네트워크(make_network.py)와 같은 표현을 쓴다.
- 열 = 층: 원청 → SK플래닛 → 서비스 → 호스트 → IP 대역(/24)
- 노드를 클릭하면 그 노드를 지나는 위아래 사슬만 밝게 남는다(경로 강조)
- 근거 등급(A·B·C)과 근거 종류(방침·앱스토어·인증서·등록인·IP 등록·이름 추측)로 거른다
- 호스트가 없는 서비스는 묶음으로 접는다

실행: python3 scripts/overview/make_explorer.py → docs/overview/skplanet-explorer.{html,png}, skplanet-explorer-path.png
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/overview"))
sys.path.insert(0, str(ROOT))
import make_layers as L  # noqa: E402

STYLE = {  # 근거 종류 → (표시 이름, 색, 점선)
    "entrust": ("원청→SK플래닛 위탁", "#3b82f6", False), "provide": ("원청→SK플래닛 제공", "#e8794a", False),
    "both": ("원청→SK플래닛 위탁·제공", "#8b7cf6", False), "policy": ("방침 원문·사례 문서", "#9ca3af", False),
    "case": ("사례 문서", "#9ca3af", True), "play": ("앱스토어(개발사 일치)", "#60a5fa", False),
    "ct_org": ("SK플래닛 명의 인증서", "#f97316", True), "guess": ("사업 단어 이름 추측", "#eab308", True),
    "registrant": ("도메인 등록인 SK플래닛", "#38bdf8", True), "ipowner": ("IP 등록 정보 SK플래닛", "#a78bfa", True),
    "dns": ("공개 DNS", "#4b5563", False), "dns_subj": ("SK플래닛 대역으로", "#3b82f6", False),
    "sibling": ("이름 형제(C등급)", "#3b82f6", True),
    "operator": ("웹 검색 · 약관·방침상 운영자 SK플래닛", "#22c55e", False), "search": ("웹 검색 결과", "#86efac", True), "apk": ("공개 APK 문자열", "#f59e0b", True),
    "alias": ("같은 서비스(확정)", "#2dd4bf", False), "alias_cand": ("같은 서비스 후보(사람 확인 전)", "#2dd4bf", True),
}
FILTER_GROUPS = {  # 체크박스 묶음 → 근거 종류
    "방침·사례": ["policy", "case"], "앱스토어": ["play"], "인증서": ["ct_org"], "도메인 등록인": ["registrant"],
    "IP 등록 정보": ["ipowner"], "이름 추측": ["guess", "sibling"], "웹 검색·운영자": ["operator", "search"], "앱(APK)": ["apk"], "같은 서비스 묶음": ["alias", "alias_cand"],
}
GRADE_COLOR = {"A": "#2563eb", "B": "#0891b2", "C": "#7c3aed", None: "#374151"}


def build():
    principals, services, hosts, bands, edges = L.build()
    bj = L.BJ_HOSTS
    nodes, out_edges = [], []
    used_svc = {a for a, b, st, _ in edges if a.startswith("svc:") and b.startswith("host:")}
    for org, p in principals.items():
        kt = "·".join(sorted({"outsourcing": "위탁", "third_party_provision": "제공", "sub_outsourcing": "재위탁"}.get(k, k)
                             for k in p["kinds"]))
        nodes.append({"id": f"org:{org}", "label": org, "level": 0, "shape": "box", "color": "#1e3a5f",
                      "font": {"color": "#fff", "size": 13}, "title": f"원청 · SK플래닛에 {kt}"})
    nodes.append({"id": "hub", "label": f"SK플래닛\n원청 {len(principals)}곳", "level": 1, "shape": "box", "color": "#cf5a33",
                  "font": {"color": "#fff", "size": 20}, "margin": 14, "title": "역방향 조회의 중심"})
    folded = [k for k in services if k not in used_svc]
    for k, sv in services.items():
        if k in folded:
            continue
        special = k in ("svc:ct", "svc:seed", "svc:opsearch") or k.startswith("svc:case")
        nodes.append({"id": k, "org": sv["org"], "label": sv["label"][:34], "level": 2, "shape": "box",
                      "color": "#7c2d12" if k == "svc:ct" else ("#1e40af" if k == "svc:seed" else ("#14532d" if k == "svc:opsearch" else ("#3f3f46" if special else "#1f2937"))),
                      "font": {"color": "#fff", "size": 12},
                      "title": f"{sv['label']}\n{sv['org'] or ''} · {', '.join(sorted(sv['kinds']))}\n서비스 이름 출처: "
                               f"{dict(column='방침 표의 서비스 칸', task='업무 문구의 서비스어', case='수동 조사', none='없음', **{'case+policy': '수동 조사 이름 + 같은 회사 방침'}).get(sv.get('name_source'), sv.get('name_source') or '-')}".strip()})
    if folded:
        nodes.append({"id": "svc:folded", "label": f"▸ 호스트 없는 서비스 {len(folded)}개", "level": 2, "shape": "box",
                      "shapeProperties": {"borderDashes": [4, 3]}, "color": {"background": "#3b2f1a", "border": "#c9a35b"},
                      "font": {"color": "#fff", "size": 12}, "group_children": folded,
                      "title": "도메인 후보를 찾지 못한 서비스. 클릭하면 펼친다:\n" + "\n".join(services[k]["label"] for k in folded)})
        out_edges.append({"from": "hub", "to": "svc:folded", "style": "policy", "dashes": True,
                          "color": {"color": "#c9a35b", "opacity": 0.8}, "width": 1.4})
        for k in folded:
            sv = services[k]
            nodes.append({"id": k, "label": sv["label"][:34], "level": 3, "shape": "box", "hidden": True, "color": "#1f2937",
                          "font": {"color": "#e5e7eb", "size": 11}, "title": f"{sv['label']}\n{sv['org'] or ''}"})
            out_edges.append({"from": "svc:folded", "to": k, "hidden": True, "dashes": True, "style": "policy",
                              "color": {"color": "#c9a35b", "opacity": 0.6}, "width": 1})
    for h, hv in hosts.items():
        g = bj.get(h, {})
        grade = g.get("grade")
        owner = "; ".join(sorted({(o.get("asns") or ["?"])[0] for o in hv.get("owners", [])})) or "-"
        border = {"background": GRADE_COLOR.get(grade if grade in ("A", "B", "C") else None), "border": "#facc15" if h == "rbt.nate.com" else "#111827"}
        nodes.append({"id": f"host:{h}", "label": h + (f"\n[{grade}]" if grade in ("A", "B", "C") else ""), "level": 3, "shape": "box",
                      "color": border, "borderWidth": 3 if h == "rbt.nate.com" else 1, "grade": grade or "-",
                      "font": {"color": "#fff", "size": 12, "face": "Menlo"},
                      "title": "\n".join(x for x in [h, f"등급 {grade}: {g.get('grade_reason', '')}" if grade else "등급 없음",
                                                       f"IP {', '.join(hv['ips'][:2]) or '해석 안 됨'}", f"소유 {owner}",
                                                       "기존 자산관리에 없던 자산(사용자 확인)" if h == "rbt.nate.com" else ""] if x)})
    for b, bv in bands.items():
        subj = b in L.SUBJECT_BANDS
        seeds = L.SUBJECT_BANDS.get(b, {}).get("seed_hosts", {})
        nodes.append({"id": f"band:{b}", "label": b + ("\nSK플래닛 대역" if subj else ""), "level": 4, "shape": "box",
                      "color": {"background": "#1d4ed8" if subj else "#27272a", "border": "#93c5fd" if subj else "#3f3f46"},
                      "font": {"color": "#fff", "size": 12, "face": "Menlo"},
                      "title": "\n".join([b, f"소유 {bv['owner']}"] + ([f"SK플래닛 근거 {len(seeds)}: " + ", ".join(
                          f"{x}({'+'.join(k)})" for x, k in list(seeds.items())[:4])] if subj else []))})
    for a, b, st, _ in edges:
        if a in folded:  # 접힌 서비스에서 나가는 선은 없다(호스트 없음)
            continue
        name, color, dash = STYLE.get(st, (st, "#9ca3af", False))
        width = 2.6 if st in ("dns_subj", "ct_org") else (2 if st in ("entrust", "provide", "both", "play", "sibling") else 1.2)
        out_edges.append({"from": a, "to": b, "style": st, "dashes": dash, "width": width, "arrows": "to",
                          "color": {"color": color, "opacity": 0.85 if st != "dns" else 0.5}, "title": name})
    # 좌표: 층별 그림의 교차 줄이기 정렬(make_layers.layout)을 그대로 쓰고 열을 넓게 편다
    cols = L.layout(principals, services, hosts, bands, edges)
    X = {0: 0, 1: 380, 2: 760, 3: 1250, 4: 1720}
    GAP = {0: 30, 1: 0, 2: 34, 3: 34, 4: 40}
    order = {}
    for ci, ids in cols.items():
        ids = [i for i in ids if i not in folded]
        if ci == 2 and folded:
            ids = ids + ["svc:folded"]
        for i, nid in enumerate(ids):
            order[nid] = (X[ci], (i - (len(ids) - 1) / 2) * GAP[ci])
    fy = order.get("svc:folded", (0, 0))[1]
    for j, k in enumerate(folded):
        order[k] = (X[2] + 230, fy + 30 + j * 26)
    top = min(y for _, y in order.values()) - 70
    for n in nodes:
        if n["id"] in order:
            n["x"], n["y"] = order[n["id"]]
    for ci, t in ((0, "원청"), (1, "SK플래닛"), (2, "서비스"), (3, "호스트(도메인)"), (4, "IP 대역(/24)")):
        nodes.append({"id": f"col:{ci}", "label": t, "x": X[ci], "y": top, "shape": "text", "fixed": True,
                      "font": {"color": "#94a3b8", "size": 18, "bold": True}, "chosen": False})
    counts = {"원청": len(principals), "서비스(호스트 있음)": len(services) - len(folded), "호스트": len(hosts),
              "IP 대역": len(bands), "SK플래닛 대역": len(L.SUBJECT_BANDS),
              "등급 A·B·C": sum(1 for h in hosts if bj.get(h, {}).get("grade") in ("A", "B", "C"))}
    return nodes, out_edges, counts


def page(nodes, edges, counts):
    m = "".join(f'<div class="metric"><span>{html.escape(k)}</span><strong>{v}</strong></div>' for k, v in counts.items())
    styles_used = sorted({e["style"] for e in edges})
    groups = "".join(f'<label><input type="checkbox" class="ev" value="{html.escape(",".join(v))}" checked> {html.escape(k)}</label>'
                     for k, v in FILTER_GROUPS.items() if set(v) & set(styles_used))
    legend = "".join(f'<i style="border-color:{c};{"border-top-style:dashed;" if d else ""}"></i>{html.escape(n)}<br>'
                     for st, (n, c, d) in STYLE.items() if st in styles_used)
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>관계 → 서버 탐색기 — SK플래닛</title>
<script src="../flow-map/vis-network.min.js"></script>
<style>
body{{margin:0;background:#111827;color:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Segoe UI",sans-serif;height:100vh;display:flex;flex-direction:column}}
header{{padding:14px 22px 10px;border-bottom:1px solid #263244;background:#0f172a}}
h1{{margin:0 0 6px;font-size:23px;font-weight:760}}
.subtitle{{margin:0;color:#a8b3c4;font-size:13.5px;line-height:1.55;max-width:1550px}}
.subtitle b{{color:#fff}}
.row{{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:10px}}
.metrics{{display:flex;gap:8px;flex-wrap:wrap}}
.metric{{border:1px solid #2d3a4f;background:#151f33;border-radius:8px;padding:7px 10px;min-width:96px}}
.metric span{{display:block;color:#91a0b5;font-size:11px;margin-bottom:2px}}
.metric strong{{font-size:17px}}
.controls{{font-size:12.5px;color:#dbe3ef;line-height:2}}
.controls b{{color:#fff;margin-right:6px}}
.controls label{{margin-right:10px;cursor:pointer}}
.controls button{{background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:4px 9px;font-size:12px;margin-right:5px;cursor:pointer}}
#network{{flex:1;min-height:720px}}
.cols{{display:flex;justify-content:space-around;padding:6px 40px 0;color:#94a3b8;font-size:12.5px;font-weight:700;background:#111827}}
.legend summary{{cursor:pointer}}
.legend{{position:absolute;right:16px;top:178px;z-index:2;background:rgba(15,23,42,.94);border:1px solid #2d3a4f;border-radius:8px;padding:9px 11px;color:#dbe3ef;font-size:11.5px;line-height:1.75}}
.legend b{{display:block;color:#fff;margin-bottom:3px}}
.legend i{{display:inline-block;width:24px;border-top:3px solid;margin-right:6px;vertical-align:middle}}
.legend s{{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
#hint{{position:absolute;left:18px;bottom:70px;z-index:2;background:rgba(15,23,42,.9);border:1px solid #2d3a4f;border-radius:8px;padding:7px 10px;font-size:12px;color:#e2e8f0;max-width:620px;white-space:pre-line;display:none}}
</style></head><body>
<header>
<h1>관계 → 서비스 → 도메인 → IP 대역 탐색기 (SK플래닛)</h1>
<p class="subtitle">왼쪽부터 원청 · SK플래닛 · 서비스 · 호스트 · IP 대역. <b>노드를 클릭하면 그 노드를 지나는 사슬만 밝게 남는다</b>(빈 곳을 클릭하면 해제).
선 모양이 근거 종류, 호스트 색이 근거 등급이다. A: 호스트 자체가 SK플래닛 근거(인증서·도메인 등록인·IP 등록), B: SK플래닛 대역 안, C: 이름 형제.
공개 자료만 사용했고 운영 주체 확정은 내부 대조로 한다.</p>
<div class="row"><div class="metrics">{m}</div>
<div class="controls"><b>근거 등급</b>{''.join(f'<label><input type="checkbox" class="gr" value="{g}" checked> {g}</label>' for g in ("A", "B", "C", "-"))}
<br><b>근거 종류</b>{groups}
<br><button id="expandAll">모두 펼치기</button><button id="collapseAll">모두 접기</button><button id="fit">화면 맞춤</button>
<button id="ex1">예: rbt.nate.com</button><button id="ex4">예: 벨링(wappolicy)</button><button id="ex2">예: AIR 대역</button><button id="ex3">예: 원청 SK텔레콤</button><button id="ex5">예: SK가스 행복충전</button><button id="ex6">예: SK텔레콤 컬러링</button></div></div>
</header>
<details class="legend"><summary><b style="display:inline">범례</b> (클릭)</summary>{legend}<br><s style="background:#2563eb"></s>A <s style="background:#0891b2"></s>B <s style="background:#7c3aed"></s>C <s style="background:#374151"></s>등급 없음<br>
<s style="background:#1d4ed8"></s>SK플래닛 대역 <s style="border:2px solid #facc15"></s>몰랐던 자산</details>
<div id="hint"></div>
<div id="network"></div>
<script>
const NODES = {json.dumps(nodes, ensure_ascii=False)};
const EDGES = {json.dumps(edges, ensure_ascii=False)}.map((e, i) => ({{id: 'e' + i, ...e}}));
const tip = t => {{ if (!t) return undefined; const d = document.createElement('div'); d.style.whiteSpace = 'pre-line'; d.style.maxWidth = '520px'; d.textContent = t; return d; }};
const nodes = new vis.DataSet(NODES.map(n => ({{...n, title: tip(n.title)}})));
const edges = new vis.DataSet(EDGES.map(e => ({{...e, title: tip(e.title)}})));
const net = new vis.Network(document.getElementById('network'), {{nodes, edges}}, {{
  nodes: {{borderWidth: 1, margin: 7, widthConstraint: {{maximum: 280}}, fixed: true}},
  edges: {{smooth: {{type: 'cubicBezier', forceDirection: 'horizontal', roundness: .4}}, arrows: {{to: {{enabled: true, scaleFactor: .55}}}}}},
  physics: false, interaction: {{hover: true, tooltipDelay: 80, navigationButtons: true}}
}});
const byId = Object.fromEntries(NODES.map(n => [n.id, n]));
const out = {{}}, inc = {{}};
EDGES.forEach(e => {{ (out[e.from] = out[e.from] || []).push(e); (inc[e.to] = inc[e.to] || []).push(e); }});
function chain(id) {{  // 위(들어오는 쪽)와 아래(나가는 쪽)로 따라간 노드·선
  const ns = new Set([id]), es = new Set();
  const walk = (start, map, key) => {{ const st = [start]; while (st.length) {{ const x = st.pop(); (map[x] || []).forEach(e => {{
      if (e.hidden) return; es.add(e.id); const y = e[key]; if (!ns.has(y)) {{ ns.add(y); if (y !== 'hub') st.push(y); }} }}); }} }};
  walk(id, inc, 'from'); walk(id, out, 'to');
  if (id !== 'hub' && ns.has('hub')) {{
    // 원청 → SK플래닛 선은 서비스별이 아니므로, 사슬에 든 서비스를 방침에 적은 원청만 켠다
    const orgs = new Set([...ns].filter(x => x.startsWith('svc:') && byId[x] && byId[x].org).map(x => 'org:' + byId[x].org));
    (inc['hub'] || []).forEach(e => {{ if (orgs.has(e.from)) {{ es.add(e.id); ns.add(e.from); }} }});
  }}
  return {{ns, es}};
}}
function chainOf(id) {{
  if (!id.startsWith('org:')) return chain(id);
  // 원청을 누르면 그 원청이 방침에 적은 서비스 쪽으로만 내려간다
  const keep = new Set([id, 'hub']), kes = new Set();
  (out[id] || []).forEach(e => kes.add(e.id));
  NODES.filter(n => n.id.startsWith('svc:') && n.org && 'org:' + n.org === id).forEach(n => {{
    const c = chain(n.id);
    c.ns.forEach(x => {{ if (!x.startsWith('org:') || x === id) keep.add(x); }});
    c.es.forEach(x => {{ const e = EDGES.find(y => y.id === x); if (!e.from.startsWith('org:') || e.from === id) kes.add(x); }});
  }});
  return {{ns: keep, es: kes}};
}}
function highlight(id) {{
  const hint = document.getElementById('hint');
  if (!id) {{
    nodes.update(NODES.map(n => ({{id: n.id, opacity: 1}})));
    edges.update(EDGES.map(e => ({{id: e.id, color: e.color}})));
    hint.style.display = 'none'; return;
  }}
  const {{ns, es}} = chainOf(id);
  nodes.update(NODES.map(n => ({{id: n.id, opacity: ns.has(n.id) || n.id.startsWith('col:') ? 1 : 0.12}})));
  edges.update(EDGES.map(e => ({{id: e.id, color: es.has(e.id) ? {{...e.color, opacity: 1}} : {{...e.color, opacity: 0.04}}}})));
  hint.textContent = (byId[id].title || id) ; hint.style.display = 'block';
}}
function setKids(id, show) {{
  const kids = byId[id].group_children || [];
  nodes.update(kids.map(k => ({{id: k, hidden: !show}})));
  edges.update(EDGES.filter(e => e.from === id).map(e => {{ e.hidden = !show; return {{id: e.id, hidden: !show}}; }}));
}}
net.on('click', p => {{
  if (!p.nodes.length) return highlight(null);
  const id = p.nodes[0];
  if (id.startsWith('col:')) return;
  if (byId[id].group_children) {{ setKids(id, nodes.get(byId[id].group_children[0]).hidden); return; }}
  highlight(id);
}});
function applyFilters() {{
  const grades = new Set([...document.querySelectorAll('.gr:checked')].map(x => x.value));
  const evs = new Set([...document.querySelectorAll('.ev:checked')].flatMap(x => x.value.split(',')));
  const allEv = new Set([...document.querySelectorAll('.ev')].flatMap(x => x.value.split(',')));
  nodes.update(NODES.filter(n => n.id.startsWith('host:')).map(n => ({{id: n.id, hidden: !grades.has(n.grade)}})));
  edges.update(EDGES.filter(e => allEv.has(e.style)).map(e => ({{id: e.id, hidden: !evs.has(e.style)}})));
}}
document.querySelectorAll('.gr,.ev').forEach(x => x.onchange = applyFilters);
document.getElementById('expandAll').onclick = () => NODES.filter(n => n.group_children).forEach(n => setKids(n.id, true));
document.getElementById('collapseAll').onclick = () => NODES.filter(n => n.group_children).forEach(n => setKids(n.id, false));
document.getElementById('fit').onclick = () => net.fit({{animation: true}});
document.getElementById('ex1').onclick = () => {{ net.selectNodes(['host:rbt.nate.com']); highlight('host:rbt.nate.com'); }};
document.getElementById('ex2').onclick = () => {{ net.selectNodes(['band:211.188.213.0/24']); highlight('band:211.188.213.0/24'); }};
document.getElementById('ex4').onclick = () => {{ net.selectNodes(['host:wappolicy.nate.com']); highlight('host:wappolicy.nate.com'); }};
document.getElementById('ex5').onclick = () => {{ const id = NODES.find(n => n.id.startsWith('svc:SK가스:'))?.id; if (id) {{ net.selectNodes([id]); highlight(id); }} }};
document.getElementById('ex6').onclick = () => {{ net.selectNodes(['svc:SK텔레콤:컬러링']); highlight('svc:SK텔레콤:컬러링'); }};
document.getElementById('ex3').onclick = () => {{ net.selectNodes(['org:SK텔레콤']); highlight('org:SK텔레콤'); }};
net.once('afterDrawing', () => net.fit({{animation: false}}));
</script></body></html>"""


def main():
    nodes, edges, counts = build()
    out = ROOT / "docs/overview/skplanet-explorer.html"
    out.write_text(page(nodes, edges, counts), encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1800, "height": 1250}, device_scale_factor=2)
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(out.as_uri())
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(out.with_suffix(".png")))
        pg.click("#ex2")
        pg.wait_for_timeout(600)
        pg.screenshot(path=str(out.parent / "skplanet-explorer-path.png"))
        b.close()
    print(counts, "errors:", errors)


if __name__ == "__main__":
    main()

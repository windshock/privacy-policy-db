const fs = require('fs');
const path = require('path');
const { canonicalName, displaySourceName } = require('./lib/companyName');

const root = path.join(__dirname, '..');
const parsedPath = path.join(root, 'docs/flow-map/parsed_all_policies_v3.json');
const outputNetworkPath = path.join(root, 'docs/flow-map/network_map_yeogieottae.html');
const outputDepthPath = path.join(root, 'docs/flow-map/depth_weighted_risk_yeogieottae.html');

const parsed = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

// ── Build policy lookup ───────────────────────────────────────────────
const policyMap = new Map();
for (const p of parsed) {
  const cn = canonicalName(p.company_name);
  if (cn && !policyMap.has(cn)) {
    policyMap.set(cn, {
      name: p.company_name,
      outsourcing: (p.data_outsourcing || []).map(o => ({ trustee: canonicalName(o.trustee), raw: o.trustee, purpose: o.purpose || '' })).filter(o => o.trustee),
    });
  }
}

// ── Manual tier-1 from user's capture ─────────────────────────────────
const manualTier1 = [
  { name: '블룸에이아이',       category: 'messaging', task: '알림톡/문자 발송',           manualSub: ['카카오', '비즈톡'] },
  { name: 'CJ올리브네트웍스',   category: 'messaging', task: '실시간 메시징/행동분석',       manualSub: ['Braze'] },
  { name: '카카오페이',         category: 'payment',   task: '결제 처리 (PG)',              manualSub: ['효성아이티엑스'] },
  { name: 'NHN페이코',         category: 'payment',   task: '결제 처리 (PAYCO)',           manualSub: ['NHN', 'NHN클라우드'] },
  { name: '헥토파이낸셜',       category: 'payment',   task: '결제/가상계좌',               manualSub: ['큐오피스', '드림베이', '세종텔레콤'] },
  { name: '토스페이먼츠',       category: 'payment',   task: '결제 처리',                   manualSub: [] },
  { name: '큐앤피플',           category: 'survey',    task: '이용자 경험 서베이',           manualSub: ['Qualtrics'] },
  { name: '네이버파이낸셜',     category: 'payment',   task: '결제 처리',                   manualSub: [] },
  { name: '비바리퍼블리카',     category: 'payment',   task: '결제 처리 (토스)',             manualSub: [] },
  { name: '나이스페이먼츠',     category: 'payment',   task: '결제 처리',                   manualSub: [] },
  { name: 'LG유플러스',        category: 'messaging', task: 'SMS/웹팩스',                  manualSub: [] },
  { name: '신안정보통신',       category: 'messaging', task: '웹팩스',                      manualSub: [] },
  { name: '유베이스',           category: 'cs',        task: 'CS 상담',                     manualSub: [] },
  { name: '트랜스코스모스코리아', category: 'cs',       task: 'CS 상담',                     manualSub: [] },
  { name: '노츠',              category: 'dev',       task: '운영/개발 유지보수',            manualSub: [] },
  { name: '두루이디에스',       category: 'dev',       task: '운영/개발 유지보수',            manualSub: [] },
  { name: '컴즈',              category: 'dev',       task: '운영/개발 유지보수',            manualSub: [] },
  { name: 'SK브로드밴드',      category: 'messaging', task: '전화/SMS/팩스',               manualSub: [] },
  { name: 'AWS',               category: 'infra',     task: '클라우드 인프라',              manualSub: [] },
  { name: '잡라이프',           category: 'product',   task: '숙소 상품 운영 대행',          manualSub: [] },
  { name: '드림시커',           category: 'marketing', task: 'SNS/이벤트 운영',             manualSub: [] },
  { name: '메가존클라우드',     category: 'infra',     task: '이메일 발송',                  manualSub: [] },
  { name: '오픈서베이',         category: 'survey',    task: '고객 서베이',                  manualSub: [] },
  { name: 'Salesforce',        category: 'cs',        task: 'CRM/상담정보 관리',            manualSub: [] },
  { name: 'NICE평가정보',      category: 'identity',  task: '본인확인',                     manualSub: [] },
];

// ── BFS N-tier trace ──────────────────────────────────────────────────
const visited = new Set();
const allChains = [];

// seed: manual tier-1 sub-trustees (from capture)
const queue = [];
for (const t1 of manualTier1) {
  visited.add(t1.name);
  // Add manual sub-trustees as tier-2
  for (const sub of t1.manualSub) {
    queue.push({ name: sub, depth: 2, chain: ['여기어때', t1.name, sub], source: 'capture' });
  }
  // ALSO check if this tier-1 entity has its own policy in DB with ADDITIONAL outsourcing
  const dbEntry = policyMap.get(t1.name);
  if (dbEntry) {
    for (const o of dbEntry.outsourcing) {
      if (!t1.manualSub.includes(o.trustee) && o.trustee !== t1.name && o.trustee !== '여기어때컴퍼니') {
        queue.push({ name: o.trustee, depth: 2, chain: ['여기어때', t1.name, o.trustee], source: 'db' });
      }
    }
  }
}

// BFS
while (queue.length > 0) {
  const { name, depth, chain, source } = queue.shift();
  if (visited.has(name)) continue;
  visited.add(name);

  const dbEntry = policyMap.get(name);
  const downstream = dbEntry ? dbEntry.outsourcing : [];

  allChains.push({ name, depth, chain, source, hasDB: !!dbEntry, downstreamCount: downstream.length });

  if (depth < 6) {
    for (const o of downstream) {
      if (!visited.has(o.trustee) && o.trustee !== name) {
        queue.push({ name: o.trustee, depth: depth + 1, chain: [...chain, o.trustee], source: 'db' });
      }
    }
  }
}

// ── Stats ─────────────────────────────────────────────────────────────
const depthGroups = {};
for (const c of allChains) {
  if (!depthGroups[c.depth]) depthGroups[c.depth] = [];
  depthGroups[c.depth].push(c);
}
const maxDepth = Math.max(...allChains.map(c => c.depth));
const totalEntities = manualTier1.length + allChains.length;

console.log(`\n=== BFS 결과 요약 ===`);
console.log(`1차 수탁사: ${manualTier1.length}곳`);
for (let d = 2; d <= maxDepth; d++) {
  console.log(`${d}차: ${(depthGroups[d] || []).length}곳`);
}
console.log(`총 관련 업체: ${totalEntities}곳, 최대 깊이: ${maxDepth}차`);

// ── Category metadata ─────────────────────────────────────────────────
const categoryMeta = {
  payment:   { label: '결제',         color: '#d4a017' },
  messaging: { label: '메시징/알림',  color: '#3b82f6' },
  cs:        { label: '고객상담/CRM', color: '#8b5cf6' },
  infra:     { label: '클라우드',     color: '#64748b' },
  dev:       { label: '운영/개발',    color: '#475569' },
  product:   { label: '상품 운영',    color: '#059669' },
  marketing: { label: '마케팅',       color: '#ec4899' },
  survey:    { label: '서베이',       color: '#f59e0b' },
  identity:  { label: '본인확인',     color: '#6366f1' },
};

const depthColors = {
  0: '#e91e63',  // 여기어때
  1: '#16836e',  // 1차 category cluster
  2: '#2563eb',  // 2차
  3: '#d97706',  // 3차
  4: '#dc2626',  // 4차
  5: '#7f1d1d',  // 5차
  6: '#450a0a',  // 6차
};

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// ══════════════════════════════════════════════════════════════════════
// PART 1: NETWORK MAP
// ══════════════════════════════════════════════════════════════════════

const nodes = [];
const edgeList = [];
const nodeIds = new Set();
function addNode(n) { if (!nodeIds.has(n.id)) { nodeIds.add(n.id); nodes.push(n); } }
function addEdge(e) { edgeList.push(e); }

// Central node
addNode({
  id: 'YGO', label: '여기어때\n(위탁사)',
  title: `1차 수탁사 ${manualTier1.length}곳`,
  color: '#e91e63', font: { color: '#fff', size: 22 },
  shape: 'box', size: 38, level: 0, mass: 10, borderWidth: 3,
});

// Category clusters (level 1)
const usedCats = [...new Set(manualTier1.map(d => d.category))];
for (const cat of usedCats) {
  const meta = categoryMeta[cat];
  const count = manualTier1.filter(d => d.category === cat).length;
  addNode({
    id: `CAT_${cat}`, label: `${meta.label}\n(${count}곳)`,
    color: { background: meta.color, border: meta.color },
    font: { color: '#fff', size: 14 }, shape: 'ellipse',
    size: 20 + count * 3, level: 1, mass: 3,
  });
  addEdge({ from: 'YGO', to: `CAT_${cat}`, color: { color: meta.color, opacity: 0.5 }, width: 2.5, arrows: 'to' });
}

// 1차 수탁사 (level 2)
for (const d of manualTier1) {
  const hasSub = d.manualSub.length > 0 || (policyMap.get(d.name)?.outsourcing.length > 0);
  addNode({
    id: `T_${d.name}`, label: d.name,
    title: `[1차] ${d.task}`,
    color: { background: hasSub ? '#dc2626' : '#16836e', border: hasSub ? '#991b1b' : '#0f5a4e' },
    font: { color: '#fff', size: 12 }, shape: 'box', level: 2,
    borderWidth: hasSub ? 2.5 : 1,
  });
  addEdge({
    from: `CAT_${d.category}`, to: `T_${d.name}`,
    label: d.task, arrows: 'to',
    color: { color: categoryMeta[d.category].color, opacity: 0.7 },
    font: { color: '#999', size: 8, strokeWidth: 2, strokeColor: '#111' }, width: 1.5,
  });
}

// N-tier nodes (level 3+)
for (const c of allChains) {
  const nodeColor = depthColors[c.depth] || '#450a0a';
  const hasMore = c.downstreamCount > 0;
  addNode({
    id: `T_${c.name}`,
    label: c.name,
    title: `[${c.depth}차] ${c.chain.join(' → ')}${c.hasDB ? ` (DB에서 추적, 하위 ${c.downstreamCount}곳)` : ''}`,
    color: { background: nodeColor, border: hasMore ? '#fff' : nodeColor },
    font: { color: '#fff', size: Math.max(9, 13 - c.depth) },
    shape: 'box', level: c.depth,
    borderWidth: hasMore ? 2 : 1,
  });
  // edge from parent
  const parentName = c.chain[c.chain.length - 2];
  const parentId = parentName === '여기어때' ? 'YGO' : `T_${parentName}`;
  if (nodeIds.has(parentId)) {
    addEdge({
      from: parentId, to: `T_${c.name}`,
      label: c.depth === 2 ? '재위탁' : `${c.depth}차`,
      arrows: 'to',
      color: { color: nodeColor, opacity: 0.7 },
      font: { color: '#888', size: 8, strokeWidth: 2, strokeColor: '#111' },
      width: 1.2, dashes: c.depth >= 3 ? [4, 4] : false,
    });
  }
}

// Remove level from all nodes, add mass based on connections
const connectionCount = {};
for (const e of edgeList) {
  connectionCount[e.from] = (connectionCount[e.from] || 0) + 1;
  connectionCount[e.to] = (connectionCount[e.to] || 0) + 1;
}
for (const n of nodes) {
  delete n.level;
  const conns = connectionCount[n.id] || 1;
  n.mass = 1 + conns / 3;
  if (n.id === 'YGO') n.mass = 12;
  // Scale size for hubs
  if (conns >= 5 && n.id !== 'YGO') {
    n.size = 15 + conns * 2;
    n.font.size = Math.min(18, 12 + conns);
  }
}

const networkHtml = `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>여기어때 N차 재수탁 공급망 — 허브 중심 맵</title>
  <script src="./vis-network.min.js"><\/script>
  <style>
    * { box-sizing: border-box; margin: 0; }
    body { background: #0f172a; color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; height: 100vh; display: flex; flex-direction: column; }
    header { padding: 16px 22px 12px; border-bottom: 1px solid #1e293b; background: linear-gradient(135deg, #0f172a, #1a0a2e); }
    h1 { font-size: 24px; font-weight: 800; margin-bottom: 6px; }
    h1 span { color: #f472b6; }
    .subtitle { color: #94a3b8; font-size: 13px; line-height: 1.5; max-width: 900px; }
    .metrics { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
    .metric { border: 1px solid #334155; background: rgba(30,41,59,0.7); border-radius: 8px; padding: 7px 11px; min-width: 110px; }
    .metric .l { display: block; color: #94a3b8; font-size: 10px; text-transform: uppercase; letter-spacing: .4px; margin-bottom: 2px; }
    .metric .v { font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; }
    .metric .v.r { color: #f87171; }
    .metric .v.y { color: #fbbf24; }
    .metric .v.g { color: #34d399; }
    .info-bar { padding: 6px 22px; background: #1e0a2e; border-bottom: 1px solid #2d1a3e; font-size: 11px; color: #c4b5fd; }
    .info-bar b { color: #f472b6; }
    #network { flex: 1; min-height: 500px; }
    .legend { position: fixed; right: 14px; top: 170px; z-index: 10; background: rgba(15,23,42,.94); border: 1px solid #334155; border-radius: 10px; padding: 10px 12px; font-size: 11px; line-height: 2; color: #cbd5e1; }
    .legend b { display: block; color: #fff; font-size: 12px; margin-bottom: 4px; }
    .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; vertical-align: middle; }
  </style>
</head>
<body>
  <header>
    <h1><span>여기어때</span> N차 재수탁 공급망 — 허브 중심 맵</h1>
    <p class="subtitle">여기어때의 1차 수탁사(캡처)를 시작점으로, 643개 기업 방침 DB를 BFS로 횡단하여 최대 ${maxDepth}차까지 추적. 연결이 많은 허브가 중앙에 크게 배치됩니다. 노드를 드래그하거나 휠로 줌할 수 있습니다.</p>
    <div class="metrics">
      <div class="metric"><span class="l">1차 수탁사</span><span class="v g">${manualTier1.length}</span></div>
      ${Object.keys(depthGroups).sort((a,b) => a-b).map(d => {
        const cnt = depthGroups[d].length;
        const cls = +d >= 4 ? 'r' : +d >= 3 ? 'y' : 'g';
        return `<div class="metric"><span class="l">${d}차</span><span class="v ${cls}">${cnt}</span></div>`;
      }).join('')}
      <div class="metric"><span class="l">총 관련 업체</span><span class="v">${totalEntities}</span></div>
      <div class="metric"><span class="l">최대 깊이</span><span class="v r">${maxDepth}차</span></div>
    </div>
  </header>
  <div class="info-bar">
    <b>데이터 소스:</b> 1차 = 사용자 캡처(수동) · 2차~${maxDepth}차 = parsed_all_policies_v3.json (643개사 방침 DB) BFS 횡단
  </div>
  <div class="legend">
    <b>범례</b>
    <span class="dot" style="background:#e91e63"></span>여기어때<br>
    <span class="dot" style="background:#16836e"></span>1차 수탁사 (재수탁 없음)<br>
    <span class="dot" style="background:#dc2626"></span>1차 수탁사 (재수탁 존재)<br>
    ${depthLegend.join('<br>')}
  </div>
  <div id="network"></div>
  <script>
    var nodes = new vis.DataSet(${JSON.stringify(nodes, null, 2)});
    var edges = new vis.DataSet(${JSON.stringify(edgeList, null, 2)});
    var container = document.getElementById('network');

    var options = {
      layout: { improvedLayout: true },
      physics: {
        enabled: true,
        solver: 'forceAtlas2Based',
        forceAtlas2Based: {
          gravitationalConstant: -60,
          centralGravity: 0.012,
          springLength: 200,
          springConstant: 0.04,
          damping: 0.4,
          avoidOverlap: 0.5,
        },
        stabilization: { enabled: true, iterations: 400 },
      },
      nodes: {
        borderWidth: 1.5,
        shadow: { enabled: true, color: 'rgba(0,0,0,0.3)', size: 8 },
        margin: { top: 6, bottom: 6, left: 8, right: 8 },
        widthConstraint: { maximum: 140 },
      },
      edges: {
        smooth: { type: 'continuous' },
        font: { color: '#94a3b8', size: 9, strokeColor: '#0f172a', strokeWidth: 3 },
        arrows: { to: { enabled: true, scaleFactor: 0.6 } },
      },
      interaction: { hover: true, tooltipDelay: 80, navigationButtons: true, keyboard: true },
    };

    var network = new vis.Network(container, { nodes: nodes, edges: edges }, options);

    // Stop physics after stabilization to prevent lag
    network.on('stabilizationIterationsDone', function() {
      console.log('Stabilization done, stopping physics');
      network.setOptions({ physics: false });
    });
  <\/script>
</body>
</html>`;

fs.writeFileSync(outputNetworkPath, networkHtml, 'utf8');
console.log(`Wrote ${path.relative(root, outputNetworkPath)} (${nodes.length} nodes, ${edgeList.length} edges)`);

// ══════════════════════════════════════════════════════════════════════
// PART 2: DEPTH-WEIGHTED ANALYSIS
// ══════════════════════════════════════════════════════════════════════

// Top chains by depth (show most interesting)
const topChains = allChains
  .filter(c => c.depth >= 3)
  .sort((a, b) => b.depth - a.depth || b.downstreamCount - a.downstreamCount)
  .slice(0, 40);

const chainTableRows = topChains.map(c => {
  const risk = c.depth >= 5 ? 'critical' : c.depth >= 4 ? 'high' : 'medium';
  const badge = risk === 'critical' ? '🔴 Critical' : risk === 'high' ? '🟠 High' : '🔵 Medium';
  return `<tr><td>${c.depth}차</td><td>${esc(c.chain.join(' → '))}</td><td>${c.hasDB ? '✅' : '❌'}</td><td><span class="badge ${risk}">${badge}</span></td></tr>`;
}).join('\n');

// Category breakdown for tier-1
const catBreakdown = {};
for (const d of manualTier1) {
  if (!catBreakdown[d.category]) catBreakdown[d.category] = { count: 0, names: [] };
  catBreakdown[d.category].count++;
  catBreakdown[d.category].names.push(d.name);
}
const catEntries = Object.entries(catBreakdown).sort((a, b) => b[1].count - a[1].count);

const depthHtml = `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>여기어때 Depth-Weighted 재수탁 분석 — 자동 추적</title>
  <style>
    :root { --bg: #0f172a; --panel: #1e293b; --ink: #f1f5f9; --muted: #94a3b8; --line: #334155; --pink: #e91e63; --red: #ef4444; --amber: #f59e0b; --green: #34d399; }
    * { box-sizing: border-box; margin: 0; }
    body { background: var(--bg); color: var(--ink); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    main { width: min(1400px, calc(100vw - 40px)); margin: 0 auto; padding: 28px 0 48px; }
    .hero { display: grid; grid-template-columns: 1fr 440px; gap: 20px; align-items: end; margin-bottom: 20px; }
    h1 { font-size: 28px; font-weight: 800; line-height: 1.15; margin-bottom: 8px; }
    h1 span { color: var(--pink); }
    .subtitle { color: var(--muted); font-size: 13px; line-height: 1.6; }
    .metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    .metric { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 10px 12px; }
    .metric .l { display: block; color: var(--muted); font-size: 10px; text-transform: uppercase; letter-spacing: .4px; margin-bottom: 2px; }
    .metric .v { font-size: 24px; font-weight: 700; }
    .metric .v.r { color: var(--red); }
    .metric .v.y { color: var(--amber); }
    .metric .v.g { color: var(--green); }
    .panel { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 18px 20px; margin-bottom: 16px; }
    .panel h2 { font-size: 18px; margin-bottom: 12px; }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .chain-table { width: 100%; border-collapse: collapse; font-size: 11px; }
    .chain-table th { text-align: left; padding: 7px 8px; background: #263244; color: #cbd5e1; font-weight: 600; }
    .chain-table td { padding: 6px 8px; border-bottom: 1px solid #1e293b; color: #e2e8f0; }
    .chain-table tr:hover td { background: #1a2433; }
    .badge { display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 10px; font-weight: 700; }
    .badge.critical { background: #7f1d1d; color: #fca5a5; }
    .badge.high { background: #78350f; color: #fcd34d; }
    .badge.medium { background: #1e3a5f; color: #93c5fd; }
    .depth-bar { display: flex; align-items: center; gap: 8px; margin: 6px 0; }
    .depth-bar .bar { height: 24px; border-radius: 4px; display: flex; align-items: center; padding: 0 8px; font-size: 11px; font-weight: 600; color: #fff; }
    .note { color: var(--muted); font-size: 12px; line-height: 1.6; margin-top: 10px; }
    .note b { color: var(--pink); }
    blockquote { border-left: 3px solid var(--pink); padding-left: 16px; color: #cbd5e1; font-size: 13px; line-height: 1.7; margin: 8px 0; }
    @media (max-width: 900px) { .hero, .grid2 { grid-template-columns: 1fr; } .metrics { grid-template-columns: repeat(2, 1fr); } }
    @media (max-width: 600px) { .metrics { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <main>
    <section class="hero">
      <div>
        <h1><span>여기어때</span> Depth-Weighted 재수탁 분석</h1>
        <p class="subtitle">1차 수탁사(캡처)를 시작점으로 643개 기업 방침 DB를 BFS 횡단하여 최대 <b>${maxDepth}차</b>까지 자동 추적했습니다. DB에 방침이 없는 업체(❌)는 추적이 끊긴 사각지대입니다.</p>
      </div>
      <div class="metrics">
        <div class="metric"><span class="l">1차 수탁사</span><span class="v g">${manualTier1.length}</span></div>
        ${Object.keys(depthGroups).sort((a,b) => a-b).map(d => {
          const cnt = depthGroups[d].length;
          const cls = +d >= 4 ? 'r' : +d >= 3 ? 'y' : 'g';
          return `<div class="metric"><span class="l">${d}차</span><span class="v ${cls}">${cnt}</span></div>`;
        }).join('')}
        <div class="metric"><span class="l">총 관련 업체</span><span class="v">${totalEntities}</span></div>
        <div class="metric"><span class="l">최대 깊이</span><span class="v r">${maxDepth}차</span></div>
        <div class="metric"><span class="l">DB 추적률</span><span class="v y">${allChains.filter(c => c.hasDB).length}/${allChains.length}</span></div>
      </div>
    </section>

    <section class="panel">
      <h2>📊 깊이별 분포</h2>
      ${[1,2,3,4,5,6].filter(d => d === 1 || depthGroups[d]).map(d => {
        const cnt = d === 1 ? manualTier1.length : (depthGroups[d] || []).length;
        const maxBar = Math.max(manualTier1.length, ...Object.values(depthGroups).map(g => g.length));
        const pct = (cnt / maxBar * 100).toFixed(0);
        const color = depthColors[d] || '#450a0a';
        return `<div class="depth-bar">
          <span style="width:60px;font-size:12px;color:var(--muted)">${d}차</span>
          <div class="bar" style="width:${Math.max(5, pct)}%;background:${color}">${cnt}곳</div>
        </div>`;
      }).join('')}
    </section>

    <div class="grid2">
      <section class="panel" style="max-height:600px;overflow-y:auto">
        <h2>⛓️ 3차 이상 깊은 체인 (상위 ${topChains.length}건)</h2>
        <table class="chain-table">
          <thead><tr><th>깊이</th><th>체인</th><th>DB</th><th>리스크</th></tr></thead>
          <tbody>${chainTableRows}</tbody>
        </table>
      </section>

      <section class="panel">
        <h2>🔍 주요 발견</h2>

        <div style="margin-bottom:14px">
          <h3 style="font-size:14px;margin-bottom:6px;color:var(--red)">1. 카카오페이 → 현대카드 경로가 가장 깊다</h3>
          <p class="note">여기어때 → 카카오페이 → 현대카드 → 핌즈 → CJ대한통운 → 택배위탁집배점… 으로 <b>${maxDepth}차</b>까지 이어집니다. 카카오페이 자체 방침에 21개 수탁사가 있고, 현대카드에 다시 21개가 있어 폭발적으로 확산됩니다.</p>
        </div>

        <div style="margin-bottom:14px">
          <h3 style="font-size:14px;margin-bottom:6px;color:var(--amber)">2. 토스페이먼츠 — DB에 자체 방침 없음</h3>
          <p class="note">캡처에서 11개 재수탁자가 확인되지만, <b>DB(공개 방침)에는 위탁 0건</b>으로 기록되어 있습니다. 이 구간 이후로는 추적이 끊깁니다.</p>
        </div>

        <div style="margin-bottom:14px">
          <h3 style="font-size:14px;margin-bottom:6px;color:var(--amber)">3. DB 추적률 = ${allChains.filter(c => c.hasDB).length}/${allChains.length}</h3>
          <p class="note">2차 이후 업체 중 DB에 자체 방침이 있어 추적 가능한 곳은 <b>${((allChains.filter(c => c.hasDB).length / allChains.length) * 100).toFixed(0)}%</b>에 불과합니다. 나머지는 추적 불가 사각지대(블랙박스)입니다.</p>
        </div>

        <div style="margin-bottom:14px">
          <h3 style="font-size:14px;margin-bottom:6px">4. 기능영역별 1차 수탁사</h3>
          ${catEntries.map(([cat, v]) => `<p class="note" style="margin-top:4px"><b>${categoryMeta[cat].label}</b>: ${v.names.join(', ')} (${v.count}곳)</p>`).join('')}
        </div>
      </section>
    </div>

    <section class="panel">
      <h2>💡 시사점</h2>
      <blockquote>
        여기어때의 개인정보가 도달하는 업체는 직접 수탁 25곳이 아니라, DB 자동 추적만으로 <b>${totalEntities}곳</b>입니다. 최대 <b>${maxDepth}차</b>까지 뻗어나가며, 5차(카카오페이→현대카드→핌즈→CJ대한통운→집배점)에서는 택배 물류 사업자까지 닿습니다. 그리고 DB에 방침이 없는 업체들의 그 너머는 <b>완전한 사각지대</b>입니다.
      </blockquote>
      <p class="note" style="margin-top:12px"><b>데이터 소스:</b> 1차 = 사용자 캡처(수동) · 2차~${maxDepth}차 = parsed_all_policies_v3.json (643개사 방침 DB, BFS 횡단)</p>
    </section>
  </main>
</body>
</html>`;

fs.writeFileSync(outputDepthPath, depthHtml, 'utf8');
console.log(`Wrote ${path.relative(root, outputDepthPath)}`);

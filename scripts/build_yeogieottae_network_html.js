const fs = require('fs');
const path = require('path');
const { canonicalName } = require('./lib/companyName');

const root = path.join(__dirname, '..');
const parsedPath = path.join(root, 'docs/flow-map/parsed_all_policies_v3.json');
const outputPath = path.join(root, 'docs/flow-map/network_map_yeogieottae.html');

const parsed = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

const YGO = '여기어때';
const MAX_DEPTH = 5;

// ── 1차 수탁사 (사용자 캡처, 수동) ────────────────────────────────────────
const firstTier = [
  { trustee: '블룸에이아이',       task: '알림톡/문자 발송',     category: 'messaging',  manualSubs: ['카카오', '비즈톡'] },
  { trustee: 'CJ올리브네트웍스',   task: '실시간 메시징/행동분석', category: 'messaging',  manualSubs: ['Braze', 'CJ텔레닉스', '비즈니스온커뮤니케이션', '이니텍', '써머스플랫폼', 'KG모빌리언스', '메가선불카드란'] },
  { trustee: '카카오페이',         task: '결제 처리 (PG)',        category: 'payment',    manualSubs: ['효성아이티엑스', '입소스', '하나은행', '나이스디앤알', '현대카드', '하나카드', '삼성카드', '신한카드', '롯데카드', 'BC카드', '우리카드', '하나캐피탈', 'BNK캐피탈', 'NH농협캐피탈', '현대캐피탈', '모딜카', '케이티스카이라이프', '아이즈비전', '한국케이블텔레콤', '유니컴즈', '미디어로그', 'SK텔링크'] },
  { trustee: 'NHN페이코',         task: '결제 처리 (PAYCO)',     category: 'payment',    manualSubs: ['NHN', 'NHN클라우드', '엔에이치엔'] },
  { trustee: '헥토파이낸셜',       task: '결제/가상계좌',         category: 'payment',    manualSubs: ['큐오피스', '드림베이', '세종텔레콤'] },
  { trustee: '토스페이먼츠',       task: '결제 처리',            category: 'payment',    manualSubs: ['토스씨엑스', '애버커스', '쿠콘', '인비즈넷', '씽크에이티', '미래신용정보', '에스엠신용정보', 'AmazonWebServicesInc.', '한국모바일인증', '다날', '리드워크', '코밴', '금융결제원'] },
  { trustee: '큐앤피플',           task: '이용자 경험 서베이',    category: 'survey',     manualSubs: ['Qualtrics'] },
  { trustee: '네이버파이낸셜',     task: '결제 처리',            category: 'payment' },
  { trustee: '비바리퍼블리카',     task: '결제 처리 (토스)',      category: 'payment' },
  { trustee: '나이스페이먼츠',     task: '결제 처리',            category: 'payment' },
  { trustee: 'LG유플러스',        task: 'SMS/웹팩스',           category: 'messaging',  manualSubs: ['이커머스테크', 'LB휴넷'] },
  { trustee: '신안정보통신',       task: '웹팩스',               category: 'messaging' },
  { trustee: '유베이스',           task: 'CS 상담',              category: 'cs' },
  { trustee: '트랜스코스모스코리아', task: 'CS 상담',             category: 'cs' },
  { trustee: '노츠',              task: '운영/개발 유지보수',     category: 'dev' },
  { trustee: '두루이디에스',       task: '운영/개발 유지보수',     category: 'dev' },
  { trustee: '컴즈',              task: '운영/개발 유지보수',     category: 'dev' },
  { trustee: 'SK브로드밴드',      task: '전화/SMS/팩스',         category: 'messaging' },
  { trustee: 'AWS',               task: '클라우드 인프라',        category: 'infra' },
  { trustee: '잡라이프',           task: '숙소 상품 운영 대행',    category: 'product' },
  { trustee: '드림시커',           task: 'SNS/이벤트 운영',       category: 'marketing' },
  { trustee: '메가존클라우드',     task: '이메일 발송',           category: 'infra',     manualSubs: ['다우기술'] },
  { trustee: '오픈서베이',         task: '고객 서베이',           category: 'survey' },
  { trustee: 'Salesforce',        task: 'CRM/상담정보 관리',     category: 'cs' },
  { trustee: 'NICE평가정보',      task: '본인확인',              category: 'identity' },
];

// ── 2차 수탁사 수동 입력 (DB에 없는 경우) ────────────────────────────────────
const secondTierManual = [
  { trustee: '쿠콘', subs: ['비즈플레이', '웹케시네트웍스', 'KIBNET', 'NHNKCP', '금융결제원'] },
];

// ── Category metadata ─────────────────────────────────────────────────
const categoryMeta = {
  payment:   { label: '결제',            color: '#d4a017', icon: '💳' },
  messaging: { label: '메시징/알림',     color: '#3b82f6', icon: '📨' },
  cs:        { label: '고객상담/CRM',    color: '#8b5cf6', icon: '🎧' },
  infra:     { label: '클라우드/인프라',  color: '#64748b', icon: '☁️' },
  dev:       { label: '운영/개발',       color: '#475569', icon: '⚙️' },
  product:   { label: '상품 운영',       color: '#059669', icon: '🏨' },
  marketing: { label: '마케팅/이벤트',   color: '#ec4899', icon: '📣' },
  survey:    { label: '서베이/조사',     color: '#f59e0b', icon: '📊' },
  identity:  { label: '본인확인',        color: '#6366f1', icon: '🔐' },
};

// ── DB에서 위탁 관계 추출 ────────────────────────────────────────────────
const adjacency = new Map();
for (const policy of parsed) {
  const origin = canonicalName(policy.company_name);
  if (!origin) continue;
  const targets = new Set();
  for (const item of policy.data_outsourcing || []) {
    const target = canonicalName(item.trustee);
    if (target && target !== origin) {
      targets.add(target);
    }
  }
  adjacency.set(origin, targets);
}

// ── BFS 횡단으로 재수탁 체인 추적 (최대 5차) ───────────────────────────────
const visitedEdges = new Set();
const tierNodes = new Map();
for (let d = 0; d <= MAX_DEPTH; d++) {
  tierNodes.set(d, new Set());
}
tierNodes.set(0, new Set([YGO]));

// 1차 수탁사 등록
for (const t1 of firstTier) {
  tierNodes.get(1).add(t1.trustee);
}

const childMap = new Map();

function runBFS() {
  const queue = firstTier.map(t => ({ company: t.trustee, depth: 1, path: [YGO, t.trustee] }));

  while (queue.length > 0) {
    const { company, depth, path } = queue.shift();
    if (depth >= MAX_DEPTH) continue;

    // 1) 수동 입력된 하위 업체 처리 (1차 수탁사의 manualSubs)
    if (depth === 1) {
      const t1Data = firstTier.find(t => t.trustee === company);
      if (t1Data && t1Data.manualSubs && t1Data.manualSubs.length > 0) {
        for (const sub of t1Data.manualSubs) {
          if (path.includes(sub)) continue;
          const edgeKey = `${company}->${sub}`;
          if (!visitedEdges.has(edgeKey)) {
            visitedEdges.add(edgeKey);
            tierNodes.get(2).add(sub);
            if (!childMap.has(company)) childMap.set(company, new Set());
            childMap.get(company).add(sub);
            queue.push({ company: sub, depth: 2, path: [...path, sub] });
          }
        }
      }
    }

    // 1.5) 2차 수동 입력 (DB에 없는 2차 수탁사의 하위 업체)
    const t2Manual = secondTierManual.find(t => t.trustee === company);
    if (t2Manual && t2Manual.subs && t2Manual.subs.length > 0) {
      for (const sub of t2Manual.subs) {
        if (path.includes(sub)) continue;
        const edgeKey = `${company}->${sub}`;
        if (!visitedEdges.has(edgeKey)) {
          visitedEdges.add(edgeKey);
          const targetDepth = depth + 1;
          if (!tierNodes.has(targetDepth)) tierNodes.set(targetDepth, new Set());
          tierNodes.get(targetDepth).add(sub);
          if (!childMap.has(company)) childMap.set(company, new Set());
          childMap.get(company).add(sub);
          queue.push({ company: sub, depth: targetDepth, path: [...path, sub] });
        }
      }
    }

    // 2) DB에서 찾은 하위 업체 처리
    const targets = adjacency.get(company);
    if (targets && targets.size > 0) {
      for (const target of targets) {
        if (path.includes(target)) continue;
        const edgeKey = `${company}->${target}`;
        if (!visitedEdges.has(edgeKey)) {
          visitedEdges.add(edgeKey);
          if (!tierNodes.has(depth + 1)) tierNodes.set(depth + 1, new Set());
          tierNodes.get(depth + 1).add(target);
          if (!childMap.has(company)) childMap.set(company, new Set());
          childMap.get(company).add(target);
          queue.push({ company: target, depth: depth + 1, path: [...path, target] });
        }
      }
    }
  }
}

runBFS();

// ── 허브 식별 ───────────────────────────────────────────────────────────────
// Super Hub: 하위 5개 이상
const superHubs = new Set();
for (const [parent, children] of childMap.entries()) {
  if (children.size >= 5) superHubs.add(parent);
}

// Bridge Hub: 상위 2개 이상 AND 하위 1개 이상 (중계 거점, 기준 완화)
const parentMap = new Map(); // child -> Set of parents
for (const [parent, children] of childMap.entries()) {
  for (const child of children) {
    if (!parentMap.has(child)) parentMap.set(child, new Set());
    parentMap.get(child).add(parent);
  }
}

const bridgeHubs = new Set();
for (const [child, parents] of parentMap.entries()) {
  if (parents.size >= 2 && childMap.has(child) && childMap.get(child).size >= 1) {
    bridgeHubs.add(child);
  }
}

// Ultimate Hub: 두 조건 모두 만족
const ultimateHubs = new Set();
for (const hub of superHubs) {
  if (bridgeHubs.has(hub)) ultimateHubs.add(hub);
}

// ── vis.js nodes & edges 생성 ───────────────────────────────────────────────
const nodes = [];
const edges = [];
const nodeIds = new Set();

function addNode(n) {
  if (!nodeIds.has(n.id)) {
    nodeIds.add(n.id);
    nodes.push(n);
  }
}
function addEdge(e) { edges.push(e); }

// 중앙 노드
addNode({
  id: 'YGO',
  label: '여기어때\n(위탁사)',
  title: `1차 수탁사 ${firstTier.length}곳`,
  color: '#e91e63',
  font: { color: '#fff', size: 22, bold: true },
  shape: 'box',
  size: 38,
  level: 0,
  mass: 10,
  borderWidth: 3,
  important: true,
});

// 카테고리 클러스터 노드
const usedCategories = [...new Set(firstTier.map(t => t.category))];
for (const cat of usedCategories) {
  const meta = categoryMeta[cat];
  const count = firstTier.filter(t => t.category === cat).length;
    addNode({
      id: `CAT_${cat}`,
      label: `${meta.icon} ${meta.label}\n(${count}곳)`,
      color: { background: meta.color, border: meta.color },
      font: { color: '#fff', size: 14 },
      shape: 'ellipse',
      size: 20 + count * 3,
      level: 1,
      mass: 3,
      important: true,
    });
  addEdge({
    from: 'YGO',
    to: `CAT_${cat}`,
    color: { color: meta.color, opacity: 0.5 },
    width: 2.5,
    arrows: 'to',
    smooth: { type: 'cubicBezier', forceDirection: 'horizontal', roundness: 0.3 },
  });
}

// 1차 수탁사
for (const t1 of firstTier) {
  const meta = categoryMeta[t1.category];
  const hasSubTrustees = childMap.has(t1.trustee) && childMap.get(t1.trustee).size > 0;
  const isSuper = superHubs.has(t1.trustee);
  const isBridge = bridgeHubs.has(t1.trustee);
  const isUltimate = ultimateHubs.has(t1.trustee);

  addNode({
    id: `T_${t1.trustee}`,
    label: t1.trustee,
    title: `[1차] ${t1.task}${hasSubTrustees ? `\n→ 하위 ${childMap.get(t1.trustee).size}곳` : ''}${isBridge ? `\n↝ 상위 ${parentMap.get(t1.trustee)?.size || 0}곳` : ''}`,
    color: { background: isUltimate ? '#7c2d12' : hasSubTrustees ? '#dc2626' : '#16836e', border: isUltimate ? '#fbbf24' : hasSubTrustees ? '#991b1b' : '#0f5a4e' },
    font: { color: '#fff', size: isSuper ? 14 : 12 },
    shape: isUltimate ? 'diamond' : 'box',
    size: isSuper ? 30 : 25,
    mass: isUltimate ? 10 : isSuper ? 5 : isBridge ? 3 : 1,
    borderWidth: isUltimate ? 4 : isSuper || isBridge ? 2.5 : 1,
    important: true,
  });
  addEdge({
    from: `CAT_${t1.category}`,
    to: `T_${t1.trustee}`,
    label: t1.task,
    arrows: 'to',
    color: { color: meta.color, opacity: 0.7 },
    font: { color: '#ccc', size: 9, strokeWidth: 2, strokeColor: '#111827' },
    width: 1.5,
  });
}

// 2차~5차 노드
const tierColors = {
  2: { bg: '#2563eb', border: '#2563eb' },
  3: { bg: '#d97706', border: '#d97706' },
  4: { bg: '#dc2626', border: '#dc2626' },
  5: { bg: '#7f1d1d', border: '#7f1d1d' },
};

for (let depth = 2; depth <= MAX_DEPTH; depth++) {
  if (!tierNodes.has(depth)) continue;
  for (const company of tierNodes.get(depth)) {
    const isSuper = superHubs.has(company);
    const isBridge = bridgeHubs.has(company);
    const isUltimate = ultimateHubs.has(company);
    const hasSub = childMap.has(company) && childMap.get(company).size > 0;
    const hubSize = hasSub ? childMap.get(company).size : 0;
    const parentCount = parentMap.get(company)?.size || 0;
    const colors = tierColors[depth];

    // 주요 허브/수탁사는 크게, 그 외는 작게
    const isImportant = isSuper || isBridge || isUltimate || hubSize >= 3;

    addNode({
      id: `T_${company}`,
      label: company,
      title: `[${depth}차] ${hasSub ? `하위 ${hubSize}곳` : 'DB에서 추적'}${isBridge ? `\n↝ 상위 ${parentCount}곳` : ''}`,
      color: {
        background: isUltimate ? '#7c2d12' : colors.bg,
        border: isUltimate ? '#fbbf24' : isSuper ? '#fff' : isBridge ? '#fbbf24' : colors.border,
      },
      font: { color: '#fff', size: isImportant ? 12 : 9 },
      shape: isUltimate ? 'diamond' : 'box',
      size: isImportant ? (isSuper ? 30 : isBridge ? 25 : 20) : 15,
      mass: isUltimate ? 10 : isSuper ? Math.min(3 + hubSize / 5, 8) : isBridge ? 3 : 1,
      borderWidth: isUltimate ? 4 : isSuper || isBridge ? 2 : 1,
      important: isImportant,
    });
  }
}

// 엣지 연결
for (const [parent, children] of childMap.entries()) {
  const parentDepth = [...tierNodes.entries()].find(([d, set]) => set.has(parent))?.[0] ?? 1;
  for (const child of children) {
    const childDepth = parentDepth + 1;
    const colors = tierColors[Math.min(childDepth, 5)];
    addEdge({
      from: `T_${parent}`,
      to: `T_${child}`,
      label: childDepth === 2 ? '재위탁' : '',
      arrows: 'to',
      color: { color: colors.bg, opacity: 0.75 },
      font: { color: '#fca5a5', size: 9, strokeWidth: 2, strokeColor: '#111827' },
      width: 1.5,
      dashes: childDepth >= 3 ? [3, 3] : (childDepth === 2 ? [6, 4] : false),
    });
  }
}

// 통계
const tierCounts = {};
let total = 0;
for (let d = 0; d <= MAX_DEPTH; d++) {
  const count = tierNodes.has(d) ? tierNodes.get(d).size : 0;
  tierCounts[d] = count;
  total += count;
}
const maxDepth = [...tierNodes.keys()].filter(d => tierNodes.get(d).size > 0).reduce((a, b) => Math.max(a, b), 0);
const importantCount = nodes.filter(n => n.important).length;
const hiddenCount = nodes.length - importantCount;

// ── HTML 생성 ─────────────────────────────────────────────────────────────
const html = `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>여기어때 N차 재수탁 공급망 — 자동 추적</title>
  <script src="./vis-network.min.js"><\/script>
  <style>
    * { box-sizing: border-box; margin: 0; }
    body {
      background: #0f172a;
      color: #f1f5f9;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      height: 100vh;
      display: flex;
      flex-direction: column;
    }
    header {
      padding: 18px 24px 14px;
      border-bottom: 1px solid #1e293b;
      background: linear-gradient(135deg, #0f172a, #1a0a2e);
    }
    h1 { font-size: 26px; font-weight: 800; margin-bottom: 6px; }
    h1 span { color: #f472b6; }
    .subtitle { color: #94a3b8; font-size: 13px; line-height: 1.6; max-width: 900px; }
    .metrics {
      display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px;
    }
    .metric {
      border: 1px solid #334155; background: rgba(30,41,59,0.7);
      border-radius: 8px; padding: 8px 12px; min-width: 130px;
      backdrop-filter: blur(8px);
    }
    .metric .label { display: block; color: #94a3b8; font-size: 10px; text-transform: uppercase; letter-spacing: .5px; margin-bottom: 2px; }
    .metric .value { font-size: 22px; font-weight: 700; font-variant-numeric: tabular-nums; }
    .metric .value.danger { color: #f87171; }
    .metric .value.warn { color: #fbbf24; }
    .metric .value.ok { color: #34d399; }
    .info-bar {
      display: flex; gap: 16px; flex-wrap: wrap;
      padding: 8px 24px; background: #1e0a2e; border-bottom: 1px solid #2d1a3e;
      font-size: 12px; color: #c4b5fd;
    }
    .info-bar b { color: #f472b6; }
    .ctrl-bar {
      display: flex; gap: 12px; align-items: center; flex-wrap: wrap;
      padding: 8px 24px; background: #111827; border-bottom: 1px solid #1e293b;
      font-size: 12px; color: #cbd5e1;
    }
    .ctrl-bar label { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; user-select: none; }
    .ctrl-bar input[type="checkbox"] { width: 16px; height: 16px; cursor: pointer; accent-color: #f472b6; }
    .ctrl-bar .count { color: #94a3b8; font-size: 11px; }
    .ctrl-bar .count b { color: #fbbf24; }
    #network { flex: 1; min-height: 500px; }
    .legend {
      position: fixed; right: 16px; top: 180px; z-index: 10;
      background: rgba(15,23,42,.94); border: 1px solid #334155;
      border-radius: 10px; padding: 12px 14px;
      font-size: 11px; line-height: 2; color: #cbd5e1;
      backdrop-filter: blur(12px);
    }
    .legend b { display: block; color: #fff; font-size: 12px; margin-bottom: 4px; }
    .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; vertical-align: middle; }
  </style>
</head>
<body>
  <header>
    <h1><span>여기어때</span> N차 재수탁 공급망 — DB 자동 추적</h1>
    <p class="subtitle">여기어때의 1차 수탁사(캡처)를 시작점으로, DB에 등록된 ${parsed.length}개 기업 방침을 BFS로 횡단하여 최대 ${maxDepth}차까지 자동 추적한 결과입니다.</p>
    <div class="metrics">
      ${[1,2,3,4,5].map(d => tierCounts[d] > 0 ? `<div class="metric"><span class="label">${d}차${d === 1 ? ' 수탁사' : ''}</span><span class="value ${d >= 4 ? 'danger' : d >= 3 ? 'warn' : 'ok'}">${tierCounts[d]}</span></div>` : '').join('')}
      <div class="metric"><span class="label">총 관련 업체</span><span class="value">${total}</span></div>
      <div class="metric"><span class="label">최대 깊이</span><span class="value ${maxDepth >= 4 ? 'danger' : 'warn'}">${maxDepth}차</span></div>
    </div>
  </header>
  <div class="info-bar">
    <span><b>데이터 소스:</b> 1차 = 사용자 캡처(수동) · 2차~${maxDepth}차 = parsed_all_policies_v3.json (${parsed.length}개사 방침 DB) BFS 횡단</span>
  </div>
  <div class="ctrl-bar">
    <label><input type="checkbox" id="toggleImportant" checked> 주요 노드만 표시 <span class="count">(허브·재수탁 다수·1차 수탁사 · <b id="hiddenCount">${hiddenCount}</b>개 숨김 해제 가능)</span></label>
  </div>
  <div class="legend">
    <b>범례</b>
    <span class="dot" style="background:#e91e63"></span>여기어때 (위탁사)<br>
    <span class="dot" style="background:#3b82f6"></span>기능 영역 클러스터<br>
    <span class="dot" style="background:#16836e"></span>1차 수탁사 (재수탁 없음)<br>
    <span class="dot" style="background:#dc2626"></span>1차 수탁사 (재수탁 존재)<br>
    ${[2,3,4,5].filter(d => tierCounts[d] > 0).map(d => `<span class="dot" style="background:${tierColors[d].bg}"></span>${d}차 재수탁 (${tierCounts[d]}곳)<br>`).join('')}
    <span style="color:#fff; border:1px solid #fff; display:inline-block; width:12px; height:12px; border-radius:2px; margin-right:5px; vertical-align:middle;"></span>흰색 테두리 = Super Hub (하위 5+)<br>
    <span style="color:#fbbf24; border:1px solid #fbbf24; display:inline-block; width:12px; height:12px; border-radius:2px; margin-right:5px; vertical-align:middle;"></span>금색 테두리 = Bridge Hub (중계 거점)<br>
    <span style="background:#7c2d12; border:2px solid #fbbf24; display:inline-block; width:14px; height:14px; transform:rotate(45deg); margin-right:7px; vertical-align:middle;"></span>다이아몬드 = Ultimate Hub (Super + Bridge)
  </div>
  <div id="network"></div>
  <script>
    // 원본 보존 (필터링의 기준)
    var allNodes = ${JSON.stringify(nodes, null, 2)};
    var allEdges = ${JSON.stringify(edges, null, 2)};
    var nodesDS = new vis.DataSet();
    var edgesDS = new vis.DataSet();
    var container = document.getElementById('network');
    var network = new vis.Network(container, { nodes: nodesDS, edges: edgesDS }, {
      layout: {
        randomSeed: 42,
        improvedLayout: true,
      },
      nodes: {
        borderWidth: 1.5,
        shadow: { enabled: true, color: 'rgba(0,0,0,0.4)', size: 10, x: 3, y: 3 },
        margin: { top: 8, bottom: 8, left: 10, right: 10 },
        widthConstraint: { maximum: 160 },
      },
      edges: {
        smooth: { type: 'continuous' },
        font: { color: '#94a3b8', size: 10, strokeColor: '#0f172a', strokeWidth: 3, align: 'horizontal' },
        arrows: { to: { enabled: true, scaleFactor: 0.7 } },
      },
      physics: {
        barnesHut: {
          gravitationalConstant: -4500,
          centralGravity: 0.6,
          springLength: 70,
          springConstant: 0.08,
          damping: 0.4,
          avoidOverlap: 0.15,
        },
        stabilization: {
          iterations: 800,
          fit: true,
        },
        maxVelocity: 30,
        timestep: 0.35,
        adaptiveTimestep: true,
      },
      interaction: {
        hover: true,
        tooltipDelay: 100,
        navigationButtons: true,
        keyboard: true,
      },
    });

    // importantOnly=true 면 주요 노드만, false면 전체.
    // 엣지는 양단 노드가 모두 보일 때만 표시.
    function applyFilter(importantOnly) {
      var visibleIds = new Set();
      var visNodes = [];
      for (var i = 0; i < allNodes.length; i++) {
        var n = allNodes[i];
        if (!importantOnly || n.important) {
          visNodes.push(n);
          visibleIds.add(n.id);
        }
      }
      var visEdges = [];
      for (var j = 0; j < allEdges.length; j++) {
        var e = allEdges[j];
        if (visibleIds.has(e.from) && visibleIds.has(e.to)) {
          visEdges.push(e);
        }
      }
      // physics 켜고 안정화 → 끝나면 확 멈춤
      network.setOptions({ physics: true });
      nodesDS.clear();
      edgesDS.clear();
      nodesDS.add(visNodes);
      edgesDS.add(visEdges);
      network.stabilize();
    }

    // 안정화 완료 → physics 끄기 (더 이상 안 돈다)
    network.on('stabilizationIterationsDone', function() {
      network.setOptions({ physics: false });
      network.fit({ animation: { duration: 400, easingFunction: 'easeInOutQuad' } });
    });

    var toggle = document.getElementById('toggleImportant');
    toggle.addEventListener('change', function() {
      applyFilter(toggle.checked);
    });

    // 초기 로드: 주요 노드만 표시 (체크박스 기본값과 일치)
    applyFilter(true);
  <\/script>
</body>
</html>`;

fs.writeFileSync(outputPath, html, 'utf8');
console.log(`Wrote ${path.relative(root, outputPath)}`);
console.log(`  1차=${tierCounts[1]}, 2차=${tierCounts[2]}, 3차=${tierCounts[3]}, 4차=${tierCounts[4]}, 5차=${tierCounts[5]}, total=${total}`);

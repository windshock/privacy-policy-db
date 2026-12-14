const fs = require('fs');
const path = require('path');
const { canonicalName } = require('./lib/companyName');

const root = path.join(__dirname, '..');
const resultsPath = path.join(root, 'data/domain-resolution/results.json');
// PPDB_POLICIES_JSON으로 입력을, PPDB_OUT_SUFFIX로 출력 파일 접미사를 바꿀 수 있다(ppdb export-legacy 결과용).
const parsedPath = process.env.PPDB_POLICIES_JSON || path.join(root, 'docs/flow-map/parsed_all_policies_v3.json');
const outSuffix = process.env.PPDB_OUT_SUFFIX || '';
const withSuffix = (file) => file.replace(/(\.[a-z]+)$/, `${outSuffix}$1`);
const riskPath = withSuffix(path.join(root, 'docs/flow-map/depth_weighted_risk.json'));
const templatePath = path.join(root, 'docs/flow-map/network_map.html');
const outputPath = withSuffix(path.join(root, 'docs/flow-map/network_map_sector.html'));

const resultsData = JSON.parse(fs.readFileSync(resultsPath, 'utf8'));
const parsedData = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));
const riskData = JSON.parse(fs.readFileSync(riskPath, 'utf8'));
const template = fs.readFileSync(templatePath, 'utf8');

const DIRECT_MIN = 10;
const TRANSITIVE_MIN = 50;

const sectorMeta = {
  finance: { label: '금융업', color: '#FFD700' },
  manufacturing: { label: '제조/유통업', color: '#4CAF50' },
  technology: { label: 'IT/기술', color: '#2196F3' },
  telecom: { label: '통신업', color: '#FF9800' },
  public: { label: '공공/기타', color: '#9E9E9E' },
};

const sectorMap = new Map();
for (const row of resultsData) {
  const company = canonicalName(row.company);
  if (company) sectorMap.set(company, row.sector || 'public');
}

function outsourcingTargets(policy) {
  return new Set((policy.data_outsourcing || [])
    .map((item) => canonicalName(item.trustee))
    .filter(Boolean));
}

// 직접 위탁 그래프: origin -> target, target -> 직접 위탁한 원청 집합
const adjacency = new Map();
const directTargetsByOrigin = new Map();
const targetOrigins = new Map();
function ensureNode(node) {
  if (!adjacency.has(node)) adjacency.set(node, new Set());
}
function addDirectEdge(origin, target) {
  if (!origin || !target || origin === target) return;
  ensureNode(origin);
  ensureNode(target);
  adjacency.get(origin).add(target);
  if (!directTargetsByOrigin.has(origin)) directTargetsByOrigin.set(origin, new Set());
  directTargetsByOrigin.get(origin).add(target);
  if (!targetOrigins.has(target)) targetOrigins.set(target, new Set());
  targetOrigins.get(target).add(origin);
}
for (const policy of parsedData) {
  const origin = canonicalName(policy.company_name);
  if (!origin) continue;
  ensureNode(origin);
  for (const target of outsourcingTargets(policy)) {
    addDirectEdge(origin, target);
  }
}
const directCount = (name) => (targetOrigins.get(name) || new Set()).size;

// 재수탁 포함 전체 도달 원청 수: depth_weighted_risk.json의 upstreamCount
const primaryScenario = riskData.scenarios.find((s) => s.label === '위탁만') || riskData.scenarios[0];
const riskRows = new Map(primaryScenario.allRows.map((r) => [r.node, r]));
const upstreamCount = new Map();
for (const r of primaryScenario.allRows) upstreamCount.set(r.node, r.upstreamCount);
const isNetworkHubEligible = (name) => !riskRows.get(name)?.hiddenTailEligible;

// 재수탁 포함 모드의 산업군 -> 허브 선은 직접계약이 아니라 원청별 전체 도달성을 센다.
// analyze_depth_weighted_risk.js와 같은 최대 깊이(8)로 순환을 피하며 simple path를 따라간다.
const MAX_SEARCH_DEPTH = 8;
function computeReachableTargetsByOrigin() {
  const reachableByOrigin = new Map();
  for (const [origin, directTargets] of adjacency.entries()) {
    if (!directTargets.size) continue;
    const reached = new Set();
    const stack = [...directTargets].map((node) => ({
      node,
      depth: 1,
      path: new Set([origin, node]),
    }));

    while (stack.length) {
      const current = stack.pop();
      reached.add(current.node);
      if (current.depth >= MAX_SEARCH_DEPTH) continue;

      for (const next of adjacency.get(current.node) || []) {
        if (current.path.has(next)) continue;
        const nextPath = new Set(current.path);
        nextPath.add(next);
        stack.push({ node: next, depth: current.depth + 1, path: nextPath });
      }
    }

    reachableByOrigin.set(origin, reached);
  }
  return reachableByOrigin;
}
const reachableTargetsByOrigin = computeReachableTargetsByOrigin();

const hubColor = (c) => (c >= 30 ? '#e91e63' : c >= 15 ? '#9c27b0' : '#00bcd4');

const sectorNodes = Object.entries(sectorMeta).map(([sector, meta]) => ({
  id: `S_${sector}`, label: meta.label, color: meta.color,
  font: { color: 'white', size: 30 }, shape: 'dot', size: 40, mass: 5,
}));

// 주어진 허브 집합/카운트로 노드·엣지 생성.
// countLabel 은 노드별 툴팁 문구를 반환하는 함수(name -> string).
function buildGraph(hubSet, countOf, countLabelFn, targetsByOrigin) {
  const hubRows = [...hubSet].map((name) => ({ name, count: countOf(name) }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name, 'ko'));

  const hubNodes = hubRows.map((hub) => {
    const fontSize = Math.min(30, 12 + hub.count / 3);
    return {
      id: `E_${hub.name}`, label: `${hub.name}\n(${hub.count})`,
      title: `${hub.name} · ${countLabelFn(hub.name)} ${hub.count}곳`,
      color: hubColor(hub.count), font: { color: 'white', size: fontSize },
      shape: 'box', size: fontSize, mass: 1 + hub.count / 5,
    };
  });

  const sectorFlow = new Map();
  const hubFlow = new Map();
  const inc = (map, from, to) => {
    if (!map.has(from)) map.set(from, new Map());
    map.get(from).set(to, (map.get(from).get(to) || 0) + 1);
  };
  for (const [origin, originTargets] of targetsByOrigin.entries()) {
    const targets = [...originTargets].filter((t) => hubSet.has(t) && t !== origin);
    if (!targets.length) continue;
    const sector = sectorMap.get(origin) || 'public';
    for (const t of targets) inc(sectorFlow, sector, t);
  }
  for (const [origin, originTargets] of directTargetsByOrigin.entries()) {
    if (!hubSet.has(origin)) continue;
    for (const target of originTargets) {
      if (hubSet.has(target) && target !== origin) inc(hubFlow, origin, target);
    }
  }

  const edges = [];
  for (const [sector, targets] of sectorFlow.entries()) {
    const meta = sectorMeta[sector] || sectorMeta.public;
    for (const [target, count] of targets.entries()) {
      edges.push({ from: `S_${sector}`, to: `E_${target}`, value: Math.max(1, Math.min(15, count / 2)),
        label: `${count}개사`, font: { size: 10, align: 'middle' }, color: { color: meta.color, opacity: 0.6 }, arrows: 'to' });
    }
  }
  for (const [src, targets] of hubFlow.entries()) {
    for (const [target, count] of targets.entries()) {
      edges.push({ from: `E_${src}`, to: `E_${target}`, value: Math.max(2, Math.min(10, count)),
        dashes: true, color: { color: '#9c27b0', opacity: 0.75 }, arrows: 'to' });
    }
  }
  return { hubNodes, edges, hubCount: hubRows.length };
}

const hubSetDirect = new Set([...targetOrigins.keys()].filter((n) => directCount(n) >= DIRECT_MIN && isNetworkHubEligible(n)));
const hubSetTransitive = new Set([
  ...[...targetOrigins.keys()].filter((n) => directCount(n) >= DIRECT_MIN && isNetworkHubEligible(n)),
  ...[...upstreamCount.keys()].filter((n) => upstreamCount.get(n) >= TRANSITIVE_MIN && isNetworkHubEligible(n)),
]);

// 재수탁 모드 노드 카운트: 직접 허브는 directCount, 그 외는 upstreamCount로 표시.
// 라벨에 어떤 기준으로 들어왔는지 구분한다.
const transitiveCountOf = (n) => {
  const d = directCount(n);
  const u = upstreamCount.get(n) || 0;
  return { count: Math.max(d, u), direct: d, upstream: u };
};
const transitiveCountLabel = (n) => {
  const { direct, upstream } = transitiveCountOf(n);
  if (direct >= DIRECT_MIN && upstream < TRANSITIVE_MIN) return '직접 위탁 원청';
  if (upstream >= TRANSITIVE_MIN) return '재수탁 포함 도달 원청';
  return '위탁 원청';
};

const direct = buildGraph(hubSetDirect, directCount, () => '직접 위탁 원청', directTargetsByOrigin);
const transitive = buildGraph(hubSetTransitive, (n) => transitiveCountOf(n).count, (n) => transitiveCountLabel(n), reachableTargetsByOrigin);

const GRAPHS = {
  direct: { label: `직접 위탁만 (≥${DIRECT_MIN}, 허브 ${direct.hubCount})`, nodes: direct.hubNodes, edges: direct.edges },
  transitive: { label: `재수탁 포함 (직접≥${DIRECT_MIN} 또는 도달≥${TRANSITIVE_MIN}, hidden tail 제외, 허브 ${transitive.hubCount})`, nodes: transitive.hubNodes, edges: transitive.edges },
};

// 토글 UI + 두 데이터셋 임베드 스크립트
const injectedScript = `
    var SECTOR_NODES = ${JSON.stringify(sectorNodes)};
    var GRAPHS = ${JSON.stringify(GRAPHS)};
    var nodes = new vis.DataSet([]);
    var edges = new vis.DataSet([]);
`;

const networkScript = `
    options.physics.stabilization = { enabled: true, iterations: 700 };
    options.physics.forceAtlas2Based.centralGravity = 0.03;
    options.physics.forceAtlas2Based.springLength = 220;
    options.edges.scaling = { min: 1, max: 15 };

    var network = new vis.Network(container, data, options);
    network.on("stabilizationIterationsDone", function () { network.setOptions({ physics: false }); });

    window.applyMode = function (mode) {
      var g = GRAPHS[mode];
      nodes.clear(); edges.clear();
      nodes.add(SECTOR_NODES.concat(g.nodes));
      edges.add(g.edges);
      network.setOptions({ physics: true });
      network.stabilize(700);
      document.querySelectorAll('#mode-toggle button').forEach(function (b) {
        b.style.opacity = (b.dataset.mode === mode) ? '1' : '0.45';
      });
    };
    applyMode('direct');
`;

let html = template
  .replace(/<title>[\s\S]*?<\/title>/, '<title>수탁 생태계 집중도 — 직접/재수탁 토글</title>')
  .replace(/<h1>[\s\S]*?<\/h1>/, '<h1>수탁 생태계 집중도 — 산업군 → 허브</h1>')
  .replace(/<p>[\s\S]*?<\/p>/,
    '<p>5대 산업군 원청이 어떤 수탁 허브에 집중되는지 보여줍니다. 아래 토글로 <b>직접 위탁만</b> 볼지, <b>재수탁까지 포함</b>한 도달 기준을 함께 볼지 전환할 수 있습니다. 네트워크 맵에서는 산점도용 hidden tail risk 노드는 제외합니다.</p>'
    + '<div id="mode-toggle" style="text-align:center;margin:6px 0;">'
    + `<button data-mode="direct" onclick="applyMode('direct')" style="margin:0 4px;padding:6px 14px;cursor:pointer;background:#2a2a2a;color:#fff;border:1px solid #555;border-radius:4px;">직접 위탁만 (≥${DIRECT_MIN})</button>`
    + `<button data-mode="transitive" onclick="applyMode('transitive')" style="margin:0 4px;padding:6px 14px;cursor:pointer;background:#2a2a2a;color:#fff;border:1px solid #555;border-radius:4px;">재수탁 포함 (직접≥${DIRECT_MIN} 또는 도달≥${TRANSITIVE_MIN})</button>`
    + '</div>')
  .replace(/var nodes = \[\s*[\s\S]*?\];/m, injectedScript)
  .replace(/var edges = \[\s*[\s\S]*?\];/m, '')
  .replace('var network = new vis.Network(container, data, options);', networkScript);

fs.writeFileSync(outputPath, html, 'utf8');
console.log(`Generated ${path.relative(root, outputPath)}`);
console.log(`  direct: ${direct.hubCount} hubs, ${direct.edges.length} edges`);
console.log(`  transitive: ${transitive.hubCount} hubs, ${transitive.edges.length} edges`);

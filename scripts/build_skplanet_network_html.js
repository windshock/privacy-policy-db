const fs = require('fs');
const path = require('path');
const { canonicalName, displaySourceName } = require('./lib/companyName');

const root = path.join(__dirname, '..');
const parsedPath = path.join(root, 'docs/flow-map/parsed_all_policies_v3.json');
const resultsPath = path.join(root, 'data/domain-resolution/results.json');
const outputPath = path.join(root, 'docs/flow-map/network_map_skplanet.html');

const parsed = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));
const results = JSON.parse(fs.readFileSync(resultsPath, 'utf8'));

const SKP = 'SK플래닛';
const sectorMap = new Map();
for (const row of results) {
  const company = canonicalName(row.company);
  if (company) sectorMap.set(company, row.sector || 'public');
}

const sectorMeta = {
  finance: { label: '금융', color: '#b7791f' },
  manufacturing: { label: '제조/유통', color: '#2f855a' },
  technology: { label: 'IT/기술', color: '#2568b8' },
  telecom: { label: '통신', color: '#c05621' },
  public: { label: '공공/기타', color: '#718096' },
};

function shortName(value) {
  return displaySourceName(value)
    .replace(/^\(주\)/, '')
    .replace(/^㈜/, '')
    .replace(/㈜/g, '')
    .replace(/주식회사/g, '')
    .trim();
}

function uniqBy(array, keyFn) {
  const seen = new Map();
  for (const item of array) {
    const key = keyFn(item);
    if (!seen.has(key)) seen.set(key, item);
  }
  return [...seen.values()];
}

const incomingOutsourcing = [];
const outgoingOutsourcing = [];

for (const policy of parsed) {
  const origin = canonicalName(policy.company_name);
  if (!origin) continue;

  for (const item of policy.data_outsourcing || []) {
    const target = canonicalName(item.trustee);
    if (target === SKP && origin !== SKP) {
      incomingOutsourcing.push({
        origin,
        display: shortName(policy.company_name),
        raw: item.trustee,
        sector: sectorMap.get(origin) || 'public',
      });
    }
    if (origin === SKP && target && target !== SKP) {
      outgoingOutsourcing.push({ target, display: shortName(item.trustee) });
    }
  }

}

const incomingOut = uniqBy(incomingOutsourcing, (item) => item.origin);

const sectorCounts = new Map();
for (const item of incomingOut) {
  sectorCounts.set(item.sector, (sectorCounts.get(item.sector) || 0) + 1);
}

const majorOutgoingNames = new Set([
  'SK브로드밴드', 'AWS', '마이크로소프트', 'NHN KCP', '다날', 'KG모빌리언스',
  '다우기술', '인포뱅크', '네이버클라우드', 'SK텔레콤', '티맵모빌리티', '코스콤',
  'SK가스',
]);

const outgoingOut = uniqBy(outgoingOutsourcing, (item) => item.target);
const majorOutgoing = outgoingOut.filter((item) => majorOutgoingNames.has(item.target));
const tailOutgoing = outgoingOut.filter((item) => !majorOutgoingNames.has(item.target));

const nodes = [];
const edges = [];

function addNode(node) {
  if (nodes.some((existing) => existing.id === node.id)) return;
  nodes.push(node);
}

function addEdge(edge) {
  edges.push(edge);
}

for (const [sector, count] of sectorCounts.entries()) {
  const meta = sectorMeta[sector] || sectorMeta.public;
  addNode({
    id: `S_${sector}`,
    label: `${meta.label}\n${count}곳`,
    group: 'sector',
    color: meta.color,
    font: { color: '#ffffff', size: 17 },
    shape: 'dot',
    size: 28 + count * 2,
    level: 0,
  });
}

addNode({
  id: 'SKP',
  label: `SK플래닛\n수탁/중간 플랫폼`,
  title: `직접 위탁 ${incomingOut.length}곳 · 주요 재위탁 ${majorOutgoing.length}곳`,
  group: 'skp',
  color: '#cf5a33',
  font: { color: '#ffffff', size: 25 },
  shape: 'box',
  size: 34,
  level: 2,
  mass: 8,
});

for (const item of incomingOut) {
  addNode({
    id: `O_${item.origin}`,
    label: item.display,
    title: `위탁 원청 · ${sectorMeta[item.sector]?.label || '기타'}`,
    group: 'origin',
    color: '#2568b8',
    font: { color: '#ffffff', size: 13 },
    shape: 'box',
    level: 1,
  });
  addEdge({
    from: `S_${item.sector}`,
    to: `O_${item.origin}`,
    arrows: 'to',
    color: { color: sectorMeta[item.sector]?.color || '#718096', opacity: 0.6 },
    value: 1,
  });
  addEdge({
    from: `O_${item.origin}`,
    to: 'SKP',
    label: '위탁',
    arrows: 'to',
    color: { color: '#2568b8', opacity: 0.82 },
    value: 2.2,
  });
}

for (const item of majorOutgoing) {
  addNode({
    id: `D_${item.target}`,
    label: item.target,
    title: `SK플래닛의 주요 수탁/재수탁처`,
    group: 'downstream',
    color: '#16836e',
    font: { color: '#ffffff', size: 13 },
    shape: 'box',
    level: 3,
  });
  addEdge({
    from: 'SKP',
    to: `D_${item.target}`,
    label: '재위탁',
    arrows: 'to',
    color: { color: '#16836e', opacity: 0.82 },
    value: 2,
  });
}

if (tailOutgoing.length) {
  addNode({
    id: 'D_tail_aggregate',
    label: `기타 서비스 파트너\n${tailOutgoing.length}곳`,
    title: tailOutgoing.map((item) => item.target).sort().join(', '),
    group: 'aggregate',
    color: '#8a6f3d',
    font: { color: '#ffffff', size: 13 },
    shape: 'database',
    level: 3,
  });
  addEdge({
    from: 'SKP',
    to: 'D_tail_aggregate',
    label: `${tailOutgoing.length}곳`,
    arrows: 'to',
    dashes: true,
    color: { color: '#8a6f3d', opacity: 0.75 },
    value: 2.5,
  });
}

const incomingUnion = new Set(incomingOut.map((item) => item.origin));

const html = `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SK플래닛 중심 수탁 네트워크</title>
  <script src="./vis-network.min.js"></script>
  <style>
    body {
      margin: 0;
      background: #111827;
      color: #f8fafc;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      height: 100vh;
      display: flex;
      flex-direction: column;
    }
    header {
      padding: 16px 22px 12px;
      border-bottom: 1px solid #263244;
      background: #0f172a;
    }
    h1 {
      margin: 0 0 8px;
      font-size: 24px;
      font-weight: 760;
      letter-spacing: 0;
    }
    .subtitle {
      margin: 0;
      color: #a8b3c4;
      font-size: 14px;
      line-height: 1.5;
    }
    .metrics {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 12px;
    }
    .metric {
      border: 1px solid #2d3a4f;
      background: #151f33;
      border-radius: 8px;
      padding: 8px 11px;
      min-width: 118px;
    }
    .metric span {
      display: block;
      color: #91a0b5;
      font-size: 11px;
      margin-bottom: 3px;
    }
    .metric strong {
      font-size: 18px;
      font-variant-numeric: tabular-nums;
    }
    #network {
      flex: 1;
      min-height: 640px;
      background: #111827;
    }
    .legend {
      position: absolute;
      right: 18px;
      top: 150px;
      z-index: 2;
      background: rgba(15, 23, 42, 0.92);
      border: 1px solid #2d3a4f;
      border-radius: 8px;
      padding: 10px 12px;
      color: #dbe3ef;
      font-size: 12px;
      line-height: 1.8;
    }
    .legend b {
      display: block;
      color: #ffffff;
      margin-bottom: 4px;
    }
  </style>
</head>
<body>
  <header>
    <h1>SK플래닛 중심 수탁 네트워크</h1>
    <p class="subtitle">SK플래닛으로 들어오는 위탁 원청과, SK플래닛에서 다시 나가는 주요 재위탁처를 한 화면에 배치했다. 제3자 제공은 제외했고, 긴 꼬리 서비스 파트너는 개별 노드 대신 집계 노드로 묶었다.</p>
    <div class="metrics">
      <div class="metric"><span>직접 위탁 원청</span><strong>${incomingOut.length}</strong></div>
      <div class="metric"><span>수탁 원청 합계</span><strong>${incomingUnion.size}</strong></div>
      <div class="metric"><span>주요 재위탁처</span><strong>${majorOutgoing.length}</strong></div>
      <div class="metric"><span>기타 파트너</span><strong>${tailOutgoing.length}</strong></div>
    </div>
  </header>
  <div class="legend">
    <b>범례</b>
    파랑: 위탁 원청<br>
    주황: SK플래닛<br>
    초록: 주요 재위탁처<br>
    갈색 집계: 기타 서비스 파트너
  </div>
  <div id="network"></div>
  <script>
    const nodes = new vis.DataSet(${JSON.stringify(nodes, null, 2)});
    const edges = new vis.DataSet(${JSON.stringify(edges, null, 2)});
    const container = document.getElementById('network');
    const network = new vis.Network(container, { nodes, edges }, {
      layout: {
        hierarchical: {
          enabled: true,
          direction: 'LR',
          sortMethod: 'directed',
          levelSeparation: 230,
          nodeSpacing: 130,
          treeSpacing: 170,
        },
      },
      nodes: {
        borderWidth: 1.5,
        shadow: { enabled: true, color: 'rgba(0,0,0,0.25)', size: 8 },
        margin: 10,
        widthConstraint: { maximum: 150 },
      },
      edges: {
        smooth: { type: 'cubicBezier', forceDirection: 'horizontal', roundness: 0.35 },
        font: { color: '#dbe3ef', size: 11, strokeColor: '#111827', strokeWidth: 3 },
        arrows: { to: { enabled: true, scaleFactor: 0.75 } },
      },
      physics: false,
      interaction: {
        hover: true,
        tooltipDelay: 120,
        navigationButtons: true,
      },
    });
    network.once('afterDrawing', () => network.fit({ animation: false }));
  </script>
</body>
</html>`;

fs.writeFileSync(outputPath, html, 'utf8');
console.log(`Wrote ${path.relative(root, outputPath)}`);
console.log(`  incomingOut=${incomingOut.length}, majorOutgoing=${majorOutgoing.length}, tailAggregate=${tailOutgoing.length}`);

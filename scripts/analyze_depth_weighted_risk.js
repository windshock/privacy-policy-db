const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
// PPDB_POLICIES_JSON으로 입력을, PPDB_OUT_SUFFIX로 출력 파일 접미사를 바꿀 수 있다(ppdb export-legacy 결과용).
const parsedPath = process.env.PPDB_POLICIES_JSON || path.join(root, 'docs/flow-map/parsed_all_policies_v3.json');
const outSuffix = process.env.PPDB_OUT_SUFFIX || '';
const withSuffix = (file) => file.replace(/(\.[a-z]+)$/, `${outSuffix}$1`);
const outJsonPath = withSuffix(path.join(root, 'docs/flow-map/depth_weighted_risk.json'));
const outMdPath = withSuffix(path.join(root, 'docs/flow-map/depth_weighted_risk_report.md'));

const parsed = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

// 회사명 정규화는 공유 모듈을 단일 소스로 사용 (별칭 사전 통합)
const { canonicalName, displaySourceName } = require('./lib/companyName');

// Hidden tail risk는 "깊은 하위 재수탁 지점"을 보기 위한 별도 렌즈다.
// 대기업, 금융/통신 규제기관, 글로벌 SaaS/클라우드, 대형 계열사는 직접계약 수가 적게
// 잡히더라도 hidden tail로 해석하면 메시지가 흐려지므로 제외한다.
const HIDDEN_TAIL_EXCLUDE_NAMES = [
  'SK텔레콤', 'SK가스', 'SK텔링크', 'SK브로드밴드', 'SK플래닛', '티맵모빌리티',
  '마이크로소프트', 'Salesforce', 'Oracle', 'AWS', 'Google', '구글', '카카오',
  '네이버', '카카오페이', '카카오뱅크', '네이버파이낸셜',
  '네이버페', '네이버페이', 'KCP', '케이티외',
  '디케이테크인', '클라우드노아',
  '코스콤', 'KCB', 'NICE평가정보', '서울신용평가', '한국모바일인증',
  '하나은행', '농협은행', '신한은행', '우리은행', '국민은행', '기업은행',
  'BC카드', '비씨카드', '삼성카드', '신한카드', '하나카드', '현대카드',
  '롯데카드', '우리카드', 'KB국민카드', '국민카드',
  '하나손해보험', 'DB손해보험', '삼성화재', '현대해상', '메리츠화재',
  '하나캐피탈', '현대캐피탈', 'BNK캐피탈', 'NH농협캐피탈',
  '아모레퍼시픽', '현대퓨처넷', '로젠', 'GC케어',
].map(canonicalName);

const HIDDEN_TAIL_EXCLUDE_SET = new Set(HIDDEN_TAIL_EXCLUDE_NAMES);

const HIDDEN_TAIL_EXCLUDE_PATTERNS = [
  /은행$/,
  /카드$/,
  /캐피탈$/,
  /손해보험$/,
  /생명$/,
  /증권$/,
  /화재$/,
  /텔레콤$/,
  /브로드밴드$/,
  /모빌리티$/,
  /클라우드/,
  /페이먼츠$/,
  /페이$/,
  /페이코$/,
  /^SK/,
  /^KT$/,
  /^케이티/,
  /^LG$/,
  /^NHN/,
  /^KCP$/,
  /^NICE/,
  /^KCB$/,
  /^AWS$/,
];

function cleanDisplayName(value) {
  return String(value || '')
    .replace(/^\(주\)/, '')
    .replace(/^㈜/, '')
    .replace(/㈜/g, '')
    .replace(/주식회사/g, '')
    .replace(/유한회사/g, '')
    .trim();
}

function isExcludedFromHiddenTail(row) {
  const canonical = canonicalName(row.node || row.name);
  const display = cleanDisplayName(row.name);
  if (!canonical) return true;
  if (HIDDEN_TAIL_EXCLUDE_SET.has(canonical)) return true;
  return HIDDEN_TAIL_EXCLUDE_PATTERNS.some((pattern) => pattern.test(canonical) || pattern.test(display));
}

function multiplierForDepth(depth) {
  if (depth <= 1) return 1.0;
  if (depth === 2) return 1.5;
  if (depth === 3) return 2.25;
  return 3.0;
}

function buildGraph({ includeThirdParty }) {
  const adjacency = new Map();
  const displayNames = new Map();
  const directOrigins = new Map();

  function ensureNode(node) {
    if (!adjacency.has(node)) adjacency.set(node, new Set());
  }

  function setDisplay(canonical, display) {
    if (!canonical || displayNames.has(canonical)) return;
    displayNames.set(canonical, String(display || canonical).trim());
  }

  for (const policy of parsed) {
    const origin = canonicalName(policy.company_name);
    if (!origin) continue;

    ensureNode(origin);
    setDisplay(origin, displaySourceName(policy.company_name));

    const targets = [];
    for (const item of policy.data_outsourcing || []) {
      targets.push(item.trustee);
    }
    if (includeThirdParty) {
      for (const item of policy.third_party_provision || []) {
        targets.push(item.recipient);
      }
    }

    for (const rawTarget of targets) {
      const target = canonicalName(rawTarget);
      if (!target || target === origin) continue;
      ensureNode(target);
      setDisplay(target, rawTarget);
      adjacency.get(origin).add(target);
      if (!directOrigins.has(target)) directOrigins.set(target, new Set());
      directOrigins.get(target).add(origin);
    }
  }

  const origins = [...adjacency.entries()]
    .filter(([, targets]) => targets.size > 0)
    .map(([origin]) => origin);

  return { adjacency, displayNames, directOrigins, origins };
}

function computeDepthExposure(graph) {
  const { adjacency, origins, displayNames, directOrigins } = graph;
  const perNodeOrigins = new Map();
  const maxSearchDepth = 8;

  function record(node, origin, depth) {
    if (!perNodeOrigins.has(node)) perNodeOrigins.set(node, new Map());
    const originDepths = perNodeOrigins.get(node);
    const previous = originDepths.get(origin) || 0;
    if (depth > previous) originDepths.set(origin, depth);
  }

  for (const origin of origins) {
    const stack = [...(adjacency.get(origin) || [])].map((node) => ({
      node,
      depth: 1,
      path: new Set([origin, node]),
    }));

    while (stack.length) {
      const current = stack.pop();
      record(current.node, origin, current.depth);

      if (current.depth >= maxSearchDepth) continue;

      for (const next of adjacency.get(current.node) || []) {
        if (current.path.has(next)) continue;
        const nextPath = new Set(current.path);
        nextPath.add(next);
        stack.push({ node: next, depth: current.depth + 1, path: nextPath });
      }
    }
  }

  const rows = [];
  for (const [node, originDepths] of perNodeOrigins.entries()) {
    const histogram = { d1: 0, d2: 0, d3: 0, d4plus: 0 };
    let weightedScore = 0;
    let depthPremium = 0;
    let maxDepth = 0;
    let depthSum = 0;

    for (const depth of originDepths.values()) {
      const effectiveDepth = Math.min(depth, 4);
      const multiplier = multiplierForDepth(effectiveDepth);
      weightedScore += multiplier;
      depthPremium += multiplier - 1;
      maxDepth = Math.max(maxDepth, depth);
      depthSum += depth;

      if (depth <= 1) histogram.d1 += 1;
      else if (depth === 2) histogram.d2 += 1;
      else if (depth === 3) histogram.d3 += 1;
      else histogram.d4plus += 1;
    }

    const upstreamCount = originDepths.size;
    rows.push({
      node,
      name: cleanDisplayName(displayNames.get(node) || node),
      upstreamCount,
      directContractCount: (directOrigins.get(node) || new Set()).size,
      depth1Count: histogram.d1,
      indirectCount: upstreamCount - histogram.d1,
      weightedScore,
      depthPremium,
      maxDepth,
      averageDepth: upstreamCount ? depthSum / upstreamCount : 0,
      histogram,
    });
  }

  rows.sort((a, b) =>
    b.weightedScore - a.weightedScore ||
    b.depthPremium - a.depthPremium ||
    b.upstreamCount - a.upstreamCount ||
    a.name.localeCompare(b.name, 'ko')
  );

  for (const row of rows) {
    row.hiddenTailExcluded = isExcludedFromHiddenTail(row);
    row.hiddenTailEligible =
      row.indirectCount > 0 &&
      row.directContractCount <= 5 &&
      row.upstreamCount >= 5 &&
      !row.hiddenTailExcluded;
  }

  return rows;
}

function table(rows, columns) {
  const header = `| ${columns.map((c) => c.label).join(' | ')} |`;
  const sep = `| ${columns.map(() => '---').join(' | ')} |`;
  const body = rows.map((row) => {
    const cells = columns.map((column) => String(column.value(row)));
    return `| ${cells.join(' | ')} |`;
  });
  return [header, sep, ...body].join('\n');
}

function round(value) {
  return Number(value).toFixed(2);
}

function runScenario(label, includeThirdParty) {
  const graph = buildGraph({ includeThirdParty });
  const rows = computeDepthExposure(graph);
  const systemic = rows
    .filter((row) => !row.hiddenTailEligible)
    .slice(0, 30);
  const hiddenTail = [...rows]
    .filter((row) => row.hiddenTailEligible)
    .sort((a, b) =>
      b.depthPremium - a.depthPremium ||
      b.indirectCount - a.indirectCount ||
      b.weightedScore - a.weightedScore ||
      a.name.localeCompare(b.name, 'ko')
    )
    .slice(0, 30);
  const tailOnly = [...rows]
    .filter((row) => row.hiddenTailEligible)
    .sort((a, b) =>
      b.depthPremium - a.depthPremium ||
      b.indirectCount - a.indirectCount ||
      b.weightedScore - a.weightedScore ||
      a.name.localeCompare(b.name, 'ko')
    )
    .slice(0, 30);

  return {
    label,
    includeThirdParty,
    originCount: graph.origins.length,
    nodeCount: graph.adjacency.size,
    edgeCount: [...graph.adjacency.values()].reduce((sum, targets) => sum + targets.size, 0),
    systemic,
    hiddenTail,
    tailOnly,
    allRows: rows,
  };
}

const scenarios = [
  runScenario('위탁만', false),
  runScenario('위탁 + 제3자 제공', true),
];

const outJson = {
  generated_at: new Date().toISOString(),
  source: path.relative(root, parsedPath),
  model: {
    direction: '원청 -> 수탁사 -> 재수탁사',
    upstream_assumption: '하위 재수탁사는 역방향으로 도달 가능한 모든 상위 원청에 영향을 줄 수 있다고 가정',
    depth_scoring: {
      depth_1: 1.0,
      depth_2: 1.5,
      depth_3: 2.25,
      depth_4_or_more: 3.0,
    },
    per_origin_path_choice: '동일 원청에서 같은 노드로 여러 경로가 있으면 가장 깊은 단순 경로를 사용',
    max_search_depth: 8,
  },
  scenarios,
};

fs.writeFileSync(outJsonPath, JSON.stringify(outJson, null, 2), 'utf8');

const rankColumns = [
  { label: '순위', value: (_, index) => index + 1 },
];

function rankedTable(rows) {
  return table(rows.map((row, index) => ({ ...row, rank: index + 1 })), [
    { label: '순위', value: (row) => row.rank },
    { label: '수탁/재수탁사', value: (row) => row.name.replace(/\|/g, '/') },
    { label: '가중 점수', value: (row) => round(row.weightedScore) },
    { label: '상위원청', value: (row) => row.upstreamCount },
    { label: '직접계약', value: (row) => row.directContractCount },
    { label: '최대깊이1', value: (row) => row.depth1Count },
    { label: 'N차', value: (row) => row.indirectCount },
    { label: '깊이 프리미엄', value: (row) => round(row.depthPremium) },
    { label: '최대깊이', value: (row) => row.maxDepth },
    { label: '깊이분포', value: (row) => `1:${row.histogram.d1} / 2:${row.histogram.d2} / 3:${row.histogram.d3} / 4+:${row.histogram.d4plus}` },
  ]);
}

let markdown = `# Depth-Weighted 재수탁 위험도 분석\n\n`;
markdown += `- 생성시각: ${outJson.generated_at}\n`;
markdown += `- 입력: \`${path.relative(root, parsedPath)}\`\n`;
markdown += `- 모델: 원청에서 후보 수탁/재수탁사까지 도달 가능한 경로를 찾고, 동일 원청별 가장 깊은 단순 경로에 깊이 가중치를 부여한다.\n`;
markdown += `- 깊이 가중치: 1차=1.0, 2차=1.5, 3차=2.25, 4차 이상=3.0 cap.\n`;
markdown += `- 해석: 점수는 실제 취약점 확정이 아니라, N차로 갈수록 관리/감독/검증 가시성이 약해진다는 가정을 반영한 노출 위험도다.\n\n`;
markdown += `- Hidden Tail Risk 제외 기준: 대기업, 금융/통신 규제기관, 글로벌 SaaS/클라우드, 대형 계열사는 직접계약 수가 작게 잡혀도 hidden tail 후보에서 제외한다.\n\n`;

for (const scenario of scenarios) {
  markdown += `## ${scenario.label}\n\n`;
  markdown += `- 원청 노드: ${scenario.originCount}\n`;
  markdown += `- 전체 노드: ${scenario.nodeCount}\n`;
  markdown += `- 엣지: ${scenario.edgeCount}\n\n`;
  markdown += `### 시스템 영향권 Top 30\n\n`;
  markdown += `${rankedTable(scenario.systemic)}\n\n`;
  markdown += `### Hidden Tail Risk Top 30\n\n`;
  markdown += `직접계약 원청이 5곳 이하이고 N차 영향권이 있으면서, 대기업/금융기관/통신사/글로벌 SaaS/대형 계열사를 제외한 순위다.\n\n`;
  markdown += `${rankedTable(scenario.hiddenTail)}\n\n`;
  markdown += `### Tail-Only Risk Top 30\n\n`;
  markdown += `Hidden Tail Risk와 동일한 필터를 사용한다. 하위 호환을 위해 별도 키로도 유지한다.\n\n`;
  markdown += `${rankedTable(scenario.tailOnly)}\n\n`;
}

fs.writeFileSync(outMdPath, markdown, 'utf8');

console.log(`Wrote ${path.relative(root, outJsonPath)}`);
console.log(`Wrote ${path.relative(root, outMdPath)}`);
for (const scenario of scenarios) {
  console.log(`\n=== ${scenario.label} / 시스템 영향권 Top 10 ===`);
  for (const [index, row] of scenario.systemic.slice(0, 10).entries()) {
    console.log(`${index + 1}. ${row.name} score=${round(row.weightedScore)} upstream=${row.upstreamCount} directContracts=${row.directContractCount} indirect=${row.indirectCount} premium=${round(row.depthPremium)}`);
  }
  console.log(`\n=== ${scenario.label} / Hidden Tail Top 10 ===`);
  for (const [index, row] of scenario.hiddenTail.slice(0, 10).entries()) {
    console.log(`${index + 1}. ${row.name} score=${round(row.weightedScore)} upstream=${row.upstreamCount} directContracts=${row.directContractCount} indirect=${row.indirectCount} premium=${round(row.depthPremium)}`);
  }
  console.log(`\n=== ${scenario.label} / Tail-Only Top 10 ===`);
  for (const [index, row] of scenario.tailOnly.slice(0, 10).entries()) {
    console.log(`${index + 1}. ${row.name} score=${round(row.weightedScore)} upstream=${row.upstreamCount} directContracts=${row.directContractCount} indirect=${row.indirectCount} premium=${round(row.depthPremium)}`);
  }
}

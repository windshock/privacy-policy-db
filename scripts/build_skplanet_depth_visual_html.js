const fs = require('fs');
const path = require('path');
const { canonicalName, displaySourceName } = require('./lib/companyName');

const root = path.join(__dirname, '..');
const riskPath = path.join(root, 'docs/flow-map/depth_weighted_risk.json');
const parsedPath = path.join(root, 'docs/flow-map/parsed_all_policies_v3.json');
const outputPath = path.join(root, 'docs/flow-map/depth_weighted_risk_skplanet.html');

const risk = JSON.parse(fs.readFileSync(riskPath, 'utf8'));
const parsed = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));
const primary = risk.scenarios.find((scenario) => scenario.label === '위탁만') || risk.scenarios[0];
const SKP = 'SK플래닛';

function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function fmt(value) {
  return Number(value).toFixed(2);
}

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

function findRow(scenario) {
  return scenario.allRows.find((row) => row.node === SKP || row.name === SKP);
}

const skPrimary = findRow(primary);

if (!skPrimary) {
  throw new Error('SK플래닛 row not found in depth_weighted_risk.json');
}

function rankOf(scenario, node) {
  const rows = [...scenario.allRows].sort((a, b) =>
    b.weightedScore - a.weightedScore ||
    b.depthPremium - a.depthPremium ||
    b.upstreamCount - a.upstreamCount ||
    a.name.localeCompare(b.name, 'ko')
  );
  return rows.findIndex((row) => row.node === node || row.name === node) + 1;
}

const incomingOut = [];
const outgoingOut = [];

for (const policy of parsed) {
  const origin = canonicalName(policy.company_name);
  const originName = shortName(policy.company_name);
  if (!origin) continue;

  for (const item of policy.data_outsourcing || []) {
    const target = canonicalName(item.trustee);
    if (target === SKP && origin !== SKP) incomingOut.push({ origin, name: originName });
    if (origin === SKP && target && target !== SKP) outgoingOut.push({ target, name: shortName(item.trustee) });
  }
}

const incomingOutRows = uniqBy(incomingOut, (item) => item.origin);
const outgoingRows = uniqBy(outgoingOut, (item) => item.target);

const majorNames = new Set(['SK브로드밴드', 'AWS', '마이크로소프트', 'NHN KCP', '다날', 'KG모빌리언스', '다우기술', '인포뱅크', '네이버클라우드', 'SK텔레콤', '티맵모빌리티', '코스콤', 'SK가스']);
const majorOutgoing = outgoingRows.filter((item) => majorNames.has(item.target));
const tailOutgoing = outgoingRows.filter((item) => !majorNames.has(item.target));

const comparisonRows = uniqBy([
  ...primary.systemic.slice(0, 10),
  ...primary.tailOnly.slice(0, 10),
  skPrimary,
], (row) => row.node || row.name);

const maxDirect = Math.max(80, ...comparisonRows.map((row) => row.directContractCount));
const maxPremium = Math.max(125, ...comparisonRows.map((row) => row.depthPremium));
const maxUpstream = Math.max(...comparisonRows.map((row) => row.upstreamCount));
const plot = { x: 78, y: 46, width: 760, height: 430 };
const xThreshold = 20;
const yThreshold = 15;

function xScale(value) {
  return plot.x + Math.min(value, maxDirect) / maxDirect * plot.width;
}

function yScale(value) {
  return plot.y + plot.height - Math.min(value, maxPremium) / maxPremium * plot.height;
}

function radius(row) {
  return 6 + Math.sqrt(row.upstreamCount) / Math.sqrt(maxUpstream) * 13;
}

function pointClass(row) {
  if (row.node === SKP || row.name === SKP) return 'skp';
  if (row.hiddenTailEligible) return 'tail';
  if (row.directContractCount >= xThreshold) return 'hub';
  return 'watch';
}

function pointLabel(row) {
  if (row.node === SKP || row.name === SKP) return 'SKP';
  if (row.hiddenTailEligible) return 'T';
  return 'H';
}

function scatterPoint(row) {
  const cx = xScale(row.directContractCount);
  const cy = yScale(row.depthPremium);
  return `
    <g class="point ${pointClass(row)}">
      <circle cx="${cx.toFixed(2)}" cy="${cy.toFixed(2)}" r="${radius(row).toFixed(2)}">
        <title>${esc(row.name)} · score ${fmt(row.weightedScore)} · upstream ${row.upstreamCount} · direct ${row.directContractCount} · premium ${fmt(row.depthPremium)}</title>
      </circle>
      <text x="${cx.toFixed(2)}" y="${(cy + 3.7).toFixed(2)}">${pointLabel(row)}</text>
    </g>`;
}

function rowList(rows) {
  return rows.map((row) => `<li>${esc(row.name)}</li>`).join('');
}

function outgoingList(rows) {
  return rows.map((row) => `<li>${esc(row.target)}</li>`).join('');
}

function scoreBar(row) {
  const basePct = Math.min(100, row.upstreamCount / row.weightedScore * 100);
  const premiumPct = Math.max(0, 100 - basePct);
  return `
    <div class="scorebar">
      <span class="base" style="width:${basePct.toFixed(2)}%"></span>
      <span class="premium" style="width:${premiumPct.toFixed(2)}%"></span>
    </div>`;
}

const xCut = xScale(xThreshold);
const yCut = yScale(yThreshold);

const scatterSvg = `
  <svg viewBox="0 0 940 540" role="img" aria-label="SK플래닛 depth-weighted risk position">
    <rect class="quad tail-zone" x="${plot.x}" y="${plot.y}" width="${xCut - plot.x}" height="${yCut - plot.y}"></rect>
    <rect class="quad deep-zone" x="${xCut}" y="${plot.y}" width="${plot.x + plot.width - xCut}" height="${yCut - plot.y}"></rect>
    <rect class="quad low-zone" x="${plot.x}" y="${yCut}" width="${xCut - plot.x}" height="${plot.y + plot.height - yCut}"></rect>
    <rect class="quad hub-zone" x="${xCut}" y="${yCut}" width="${plot.x + plot.width - xCut}" height="${plot.y + plot.height - yCut}"></rect>
    <line class="cut" x1="${xCut}" y1="${plot.y}" x2="${xCut}" y2="${plot.y + plot.height}"></line>
    <line class="cut" x1="${plot.x}" y1="${yCut}" x2="${plot.x + plot.width}" y2="${yCut}"></line>
    <rect class="border" x="${plot.x}" y="${plot.y}" width="${plot.width}" height="${plot.height}"></rect>
    <text class="q-label" x="${plot.x + 18}" y="${plot.y + 28}">Hidden Tail Risk</text>
    <text class="q-label" x="${xCut + 18}" y="${plot.y + 28}">Systemic + Deep</text>
    ${[0, 10, 20, 40, 60, 80].map((tick) => `<g class="tick"><line x1="${xScale(tick)}" y1="${plot.y + plot.height}" x2="${xScale(tick)}" y2="${plot.y + plot.height + 6}"></line><text x="${xScale(tick)}" y="${plot.y + plot.height + 24}">${tick}</text></g>`).join('')}
    ${[0, 25, 50, 75, 100, 125].map((tick) => `<g class="tick"><line x1="${plot.x - 6}" y1="${yScale(tick)}" x2="${plot.x}" y2="${yScale(tick)}"></line><text x="${plot.x - 12}" y="${yScale(tick) + 4}" text-anchor="end">${tick}</text></g>`).join('')}
    <text class="axis x-axis" x="${plot.x + plot.width / 2}" y="524">직접계약 원청 수</text>
    <text class="axis y-axis" transform="translate(22 ${plot.y + plot.height / 2}) rotate(-90)">깊이 프리미엄</text>
    ${comparisonRows.map(scatterPoint).join('')}
    <g class="skp-callout" transform="translate(${Math.min(700, xScale(skPrimary.directContractCount) + 42)} ${Math.max(82, yScale(skPrimary.depthPremium) - 30)})">
      <rect x="0" y="0" width="180" height="76" rx="8"></rect>
      <text x="12" y="22">SK플래닛</text>
      <text x="12" y="43">score ${fmt(skPrimary.weightedScore)} · rank #${rankOf(primary, SKP)}</text>
      <text x="12" y="62">${skPrimary.directContractCount} direct / ${skPrimary.indirectCount} N-tier</text>
    </g>
  </svg>`;

const html = `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SK플래닛 Depth-Weighted 재수탁 위치</title>
  <style>
    :root {
      --bg: #f6f7f9;
      --panel: #ffffff;
      --ink: #17202c;
      --muted: #637083;
      --line: #d9e0ea;
      --orange: #cf5a33;
      --blue: #2568b8;
      --green: #16836e;
      --amber: #8a6f3d;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      letter-spacing: 0;
    }
    main {
      width: min(1480px, calc(100vw - 48px));
      margin: 0 auto;
      padding: 32px 0 44px;
    }
    .hero {
      display: grid;
      grid-template-columns: 1fr 430px;
      gap: 22px;
      align-items: end;
      margin-bottom: 18px;
    }
    h1 { margin: 0 0 10px; font-size: 34px; line-height: 1.12; }
    .subtitle { margin: 0; color: var(--muted); line-height: 1.55; max-width: 900px; }
    .metrics {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
    }
    .metric {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px 14px;
    }
    .metric span { display: block; color: var(--muted); font-size: 12px; margin-bottom: 5px; }
    .metric strong { font-size: 24px; font-variant-numeric: tabular-nums; }
    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
    }
    .scatter {
      padding: 18px;
      margin-bottom: 18px;
    }
    .head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 18px;
      margin-bottom: 10px;
    }
    .head h2 { margin: 0; font-size: 20px; }
    .head p { margin: 5px 0 0; color: var(--muted); font-size: 13px; line-height: 1.45; }
    .legend { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; color: var(--muted); font-size: 12px; }
    .legend span { border: 1px solid var(--line); border-radius: 999px; padding: 5px 9px; background: #fbfcfe; }
    .svg-wrap { overflow-x: auto; border-top: 1px solid var(--line); padding-top: 10px; }
    svg { display: block; width: 100%; min-width: 1060px; height: auto; }
    .quad { stroke: none; }
    .tail-zone { fill: #fff0e9; }
    .deep-zone { fill: #fde5dc; }
    .low-zone { fill: #f3f5f8; }
    .hub-zone { fill: #eaf2fe; }
    .cut { stroke: #9ca9b8; stroke-dasharray: 6 6; }
    .border { fill: none; stroke: #8fa0b4; }
    .q-label { fill: #253244; font-size: 13px; font-weight: 760; }
    .tick line { stroke: #8fa0b4; }
    .tick text { fill: var(--muted); font-size: 11px; text-anchor: middle; font-variant-numeric: tabular-nums; }
    .axis { fill: #3a4657; font-size: 13px; font-weight: 720; text-anchor: middle; }
    .point circle { stroke: #ffffff; stroke-width: 1.7; opacity: 0.9; }
    .point text { fill: #fff; font-size: 9px; font-weight: 820; text-anchor: middle; pointer-events: none; }
    .point.skp circle { fill: var(--orange); stroke: #3a140c; stroke-width: 3; }
    .point.hub circle { fill: var(--blue); }
    .point.tail circle { fill: #8a3c28; }
    .point.watch circle { fill: #8792a2; }
    .skp-callout rect { fill: #fff; stroke: var(--orange); stroke-width: 1.5; }
    .skp-callout text { fill: var(--ink); font-size: 12px; font-weight: 700; }
    .grid {
      display: grid;
      grid-template-columns: 1.05fr 0.95fr;
      gap: 18px;
      align-items: start;
    }
    .card { padding: 16px 18px; }
    .card h2 { margin: 0 0 12px; font-size: 18px; }
    .scorebar { display: flex; height: 18px; background: #edf1f5; border-radius: 999px; overflow: hidden; margin: 12px 0 8px; }
    .scorebar .base { background: var(--blue); }
    .scorebar .premium { background: var(--orange); }
    .score-legend { display: flex; gap: 14px; color: var(--muted); font-size: 12px; }
    .score-legend b { color: var(--ink); }
    .two-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    ul { margin: 0; padding-left: 18px; color: #253244; }
    li { margin: 4px 0; font-size: 13px; }
    .note { margin-top: 12px; color: var(--muted); font-size: 13px; line-height: 1.55; }
    .pill { display: inline-block; border-radius: 999px; padding: 4px 9px; background: #fff0e9; color: #9b3f28; font-weight: 740; font-size: 12px; margin-bottom: 8px; }
    @media (max-width: 980px) {
      main { width: min(100vw - 28px, 920px); }
      .hero, .grid, .two-cols { grid-template-columns: 1fr; }
      .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 620px) {
      main { width: calc(100vw - 20px); padding-top: 22px; }
      h1 { font-size: 27px; }
      .metrics { grid-template-columns: 1fr; }
      .head { display: block; }
      .legend { justify-content: flex-start; margin-top: 10px; }
    }
  </style>
</head>
<body>
  <main>
    <section class="hero">
      <div>
        <h1>SK플래닛 Depth-Weighted 재수탁 위치</h1>
        <p class="subtitle">SK플래닛을 전체 재수탁 그래프 위에 올려 보면, hidden tail이 아니라 직접 위탁과 깊은 N차 경로를 동시에 갖는 중간 플랫폼에 가깝다. 아래 수치는 위탁-only 기준이며, 제3자 제공은 제외했다.</p>
      </div>
      <div class="metrics">
        <div class="metric"><span>위탁-only 점수</span><strong>${fmt(skPrimary.weightedScore)}</strong></div>
        <div class="metric"><span>전체 순위</span><strong>#${rankOf(primary, SKP)}</strong></div>
        <div class="metric"><span>상위원청</span><strong>${skPrimary.upstreamCount}</strong></div>
        <div class="metric"><span>최대 깊이</span><strong>${skPrimary.maxDepth}</strong></div>
      </div>
    </section>

    <section class="panel scatter">
      <div class="head">
        <div>
          <h2>사분면에서 본 SK플래닛</h2>
          <p>X축은 직접계약 원청 수, Y축은 깊이 프리미엄이다. SK플래닛은 직접계약이 ${skPrimary.directContractCount}개라 hidden tail 후보에서는 제외되지만, 깊이 프리미엄이 커서 중간 플랫폼 리스크로 해석된다.</p>
        </div>
        <div class="legend">
          <span>SKP: SK플래닛</span>
          <span>H: 시스템 허브</span>
          <span>T: hidden tail 후보</span>
        </div>
      </div>
      <div class="svg-wrap">${scatterSvg}</div>
    </section>

    <section class="grid">
      <div class="panel card">
        <h2>점수 분해</h2>
        <span class="pill">Systemic intermediary</span>
        ${scoreBar(skPrimary)}
        <div class="score-legend">
          <span><b>기본 영향권</b> ${skPrimary.upstreamCount}</span>
          <span><b>깊이 프리미엄</b> ${fmt(skPrimary.depthPremium)}</span>
          <span><b>총점</b> ${fmt(skPrimary.weightedScore)}</span>
        </div>
        <p class="note">동일 원청에서 SK플래닛까지 여러 경로가 있으면 가장 깊은 단순 경로를 사용했다. 이 화면은 수탁/재수탁 관계만 사용한다.</p>
      </div>

      <div class="panel card">
        <h2>왜 hidden tail이 아닌가</h2>
        <p class="note">hidden tail은 직접계약이 거의 없고 원청 통제 밖 깊은 곳에 반복 등장하는 업체를 잡기 위한 렌즈다. SK플래닛은 직접 위탁 원청 ${incomingOutRows.length}곳이 관측되고, 대형 중간 플랫폼 성격이 강하므로 hidden tail 후보에서 제외했다.</p>
      </div>
    </section>

    <section class="grid" style="margin-top:18px">
      <div class="panel card">
        <h2>SK플래닛으로 들어오는 원청</h2>
        <strong>위탁 ${incomingOutRows.length}곳</strong>
        <ul>${rowList(incomingOutRows)}</ul>
      </div>

      <div class="panel card">
        <h2>SK플래닛에서 나가는 주요 재위탁</h2>
        <div class="two-cols">
          <div>
            <strong>주요 재위탁처 ${majorOutgoing.length}곳</strong>
            <ul>${outgoingList(majorOutgoing)}</ul>
          </div>
          <div>
            <strong>기타 서비스 파트너 ${tailOutgoing.length}곳</strong>
            <p class="note">긴 꼬리 파트너는 네트워크 맵에서 개별 노드 대신 집계한다. 개별 목록은 네트워크 HTML의 집계 노드 툴팁에 포함했다.</p>
          </div>
        </div>
      </div>
    </section>
  </main>
</body>
</html>`;

fs.writeFileSync(outputPath, html, 'utf8');
console.log(`Wrote ${path.relative(root, outputPath)}`);
console.log(`  score=${fmt(skPrimary.weightedScore)}, rank=${rankOf(primary, SKP)}, upstream=${skPrimary.upstreamCount}, direct=${skPrimary.directContractCount}, premium=${fmt(skPrimary.depthPremium)}`);

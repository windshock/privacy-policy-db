const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const inputPath = path.join(root, 'docs/flow-map/depth_weighted_risk.json');
const outputPath = path.join(root, 'docs/flow-map/depth_weighted_risk_visualization.html');

const data = JSON.parse(fs.readFileSync(inputPath, 'utf8'));
const primary = data.scenarios.find((scenario) => scenario.label === '위탁만') || data.scenarios[0];
const sensitivity = data.scenarios.find((scenario) => scenario.label === '위탁 + 제3자 제공');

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
  return String(value || '')
    .replace(/^\(주\)/, '')
    .replace(/^㈜/, '')
    .replace(/주식회사/g, '')
    .trim();
}

function uniqByName(rows) {
  const seen = new Set();
  const output = [];
  for (const row of rows) {
    const key = shortName(row.name);
    if (seen.has(key)) continue;
    seen.add(key);
    output.push(row);
  }
  return output;
}

const systemicTop = primary.systemic.slice(0, 10);
const tailTop = primary.tailOnly.slice(0, 10);
const scatterRows = uniqByName([
  ...primary.systemic.slice(0, 22),
  ...primary.tailOnly.slice(0, 24),
]).filter((row) => row.upstreamCount >= 10 || row.weightedScore >= 20);

const systemicLabels = systemicTop.slice(0, 6);
const tailLabels = tailTop.slice(0, 8);
const labelCodes = new Map();

for (const [index, row] of systemicLabels.entries()) {
  labelCodes.set(shortName(row.name), `S${index + 1}`);
}
for (const [index, row] of tailLabels.entries()) {
  labelCodes.set(shortName(row.name), `T${index + 1}`);
}

const maxDirect = Math.max(75, ...scatterRows.map((row) => row.directContractCount));
const maxPremium = Math.max(42, ...scatterRows.map((row) => row.depthPremium));
const maxUpstream = Math.max(...scatterRows.map((row) => row.upstreamCount));
const xThreshold = 20;
const yThreshold = 15;

const plot = {
  x: 86,
  y: 54,
  width: 670,
  height: 440,
};

function xScale(value) {
  return plot.x + (Math.min(value, maxDirect) / maxDirect) * plot.width;
}

function yScale(value) {
  return plot.y + plot.height - (Math.min(value, maxPremium) / maxPremium) * plot.height;
}

function pointClass(row) {
  if (row.hiddenTailEligible) return 'hidden-tail';
  if (row.directContractCount >= xThreshold && row.depthPremium >= yThreshold) return 'systemic-deep';
  if (row.directContractCount >= xThreshold && row.depthPremium < yThreshold) return 'managed-hub';
  return 'watchlist';
}

function pointRadius(row) {
  return 5 + (Math.sqrt(row.upstreamCount) / Math.sqrt(maxUpstream)) * 14;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function layoutScatterPoints(rows) {
  const points = rows.map((row, index) => {
    const label = shortName(row.name);
    const radius = pointRadius(row);
    return {
      row,
      index,
      label,
      code: labelCodes.get(label) || '',
      radius,
      x: xScale(row.directContractCount),
      y: yScale(row.depthPremium),
    };
  });

  // Deterministic collision relaxation. This keeps numeric positions close to
  // their data coordinates while separating dense tail clusters enough to read.
  for (let iteration = 0; iteration < 120; iteration += 1) {
    for (let i = 0; i < points.length; i += 1) {
      for (let j = i + 1; j < points.length; j += 1) {
        const a = points[i];
        const b = points[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        let distance = Math.sqrt(dx * dx + dy * dy);
        const minDistance = a.radius + b.radius + 7;

        if (distance >= minDistance) continue;

        if (distance < 0.01) {
          const angle = ((a.index * 37 + b.index * 17) % 360) * Math.PI / 180;
          dx = Math.cos(angle);
          dy = Math.sin(angle);
          distance = 1;
        }

        const push = (minDistance - distance) / 2;
        const ux = dx / distance;
        const uy = dy / distance;
        a.x -= ux * push;
        a.y -= uy * push;
        b.x += ux * push;
        b.y += uy * push;
      }
    }

    for (const point of points) {
      point.x = clamp(point.x, plot.x + point.radius + 2, plot.x + plot.width - point.radius - 2);
      point.y = clamp(point.y, plot.y + point.radius + 2, plot.y + plot.height - point.radius - 2);
    }
  }

  return points;
}

const scatterPoints = layoutScatterPoints(scatterRows);

function scatterPoint(point) {
  const { row, label, radius, x, y, code } = point;

  return `
    <g class="point ${pointClass(row)}">
      <circle cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="${radius.toFixed(2)}">
        <title>${esc(label)} | score ${fmt(row.weightedScore)} | upstream ${row.upstreamCount} | direct ${row.directContractCount} | premium ${fmt(row.depthPremium)}</title>
      </circle>
      ${code ? `<text class="point-code" x="${x.toFixed(2)}" y="${(y + 3.5).toFixed(2)}">${esc(code)}</text>` : ''}
    </g>`;
}

function axisTicks() {
  const xTicks = [0, 10, 20, 40, 60, 75];
  const yTicks = [0, 10, 20, 30, 40];
  return `
    ${xTicks.map((tick) => {
      const x = xScale(tick);
      return `<g class="tick"><line x1="${x}" y1="${plot.y + plot.height}" x2="${x}" y2="${plot.y + plot.height + 6}"></line><text x="${x}" y="${plot.y + plot.height + 24}">${tick}</text></g>`;
    }).join('')}
    ${yTicks.map((tick) => {
      const y = yScale(tick);
      return `<g class="tick"><line x1="${plot.x - 6}" y1="${y}" x2="${plot.x}" y2="${y}"></line><text x="${plot.x - 12}" y="${y + 4}" text-anchor="end">${tick}</text></g>`;
    }).join('')}`;
}

function quadrantLabel(x, y, title, subtitle) {
  return `
    <g class="quadrant-label" transform="translate(${x}, ${y})">
      <text class="q-title" x="0" y="0">${esc(title)}</text>
      <text class="q-sub" x="0" y="18">${esc(subtitle)}</text>
    </g>`;
}

const xCut = xScale(xThreshold);
const yCut = yScale(yThreshold);

function labelRailGroup(title, rows, prefix, y) {
  const entryHeight = 22;
  const height = 34 + rows.length * entryHeight;
  const entries = rows.map((row, index) => {
    const code = `${prefix}${index + 1}`;
    const entryY = 30 + index * entryHeight;
    return `
      <g class="rail-entry" transform="translate(12 ${entryY})">
        <rect class="rail-code ${prefix === 'S' ? 'code-systemic' : 'code-tail'}" x="0" y="-13" width="28" height="17" rx="5"></rect>
        <text class="rail-code-text" x="14" y="0">${code}</text>
        <text class="rail-name" x="36" y="0">${esc(shortName(row.name))}</text>
        <text class="rail-score" x="184" y="0">${fmt(row.weightedScore)}</text>
      </g>`;
  }).join('');

  return `
    <g class="label-rail" transform="translate(780 ${y})">
      <rect class="rail-box" x="0" y="0" width="206" height="${height}" rx="8"></rect>
      <text class="rail-title" x="12" y="19">${esc(title)}</text>
      ${entries}
    </g>`;
}

const scatterSvg = `
  <svg viewBox="0 0 1000 560" role="img" aria-label="Depth-weighted subcontracting risk quadrant scatter plot">
    <rect class="quad quad-tail" x="${plot.x}" y="${plot.y}" width="${xCut - plot.x}" height="${yCut - plot.y}"></rect>
    <rect class="quad quad-systemic" x="${xCut}" y="${plot.y}" width="${plot.x + plot.width - xCut}" height="${yCut - plot.y}"></rect>
    <rect class="quad quad-low" x="${plot.x}" y="${yCut}" width="${xCut - plot.x}" height="${plot.y + plot.height - yCut}"></rect>
    <rect class="quad quad-managed" x="${xCut}" y="${yCut}" width="${plot.x + plot.width - xCut}" height="${plot.y + plot.height - yCut}"></rect>
    <line class="cut-line" x1="${xCut}" y1="${plot.y}" x2="${xCut}" y2="${plot.y + plot.height}"></line>
    <line class="cut-line" x1="${plot.x}" y1="${yCut}" x2="${plot.x + plot.width}" y2="${yCut}"></line>
    <rect class="plot-border" x="${plot.x}" y="${plot.y}" width="${plot.width}" height="${plot.height}"></rect>
    ${quadrantLabel(plot.x + 18, plot.y + 28, 'Hidden Tail Risk', '직접계약은 적고 깊이 프리미엄은 큼')}
    ${quadrantLabel(xCut + 18, plot.y + 28, 'Systemic + Deep Risk', '직접 영향권도 크고 N차 노출도 큼')}
    ${axisTicks()}
    <text class="axis-title x-axis" x="${plot.x + plot.width / 2}" y="542">직접계약 원청 수</text>
    <text class="axis-title y-axis" transform="translate(24 ${plot.y + plot.height / 2}) rotate(-90)">깊이 프리미엄</text>
    ${scatterPoints.sort((a, b) => b.radius - a.radius).map(scatterPoint).join('')}
    ${labelRailGroup('Systemic Hubs', systemicLabels, 'S', 72)}
    ${labelRailGroup('Hidden Tail Risk', tailLabels, 'T', 262)}
  </svg>`;

function rankRows(rows, mode) {
  const maxScore = Math.max(...rows.map((row) => row.weightedScore));
  return rows.map((row, index) => {
    const width = Math.max(6, (row.weightedScore / maxScore) * 100);
    return `
      <tr>
        <td class="rank">${index + 1}</td>
        <td>
          <div class="name">${esc(shortName(row.name))}</div>
          <div class="micro">${row.upstreamCount} upstream · ${row.directContractCount} direct · ${row.indirectCount} N-tier</div>
        </td>
        <td class="num">${fmt(row.weightedScore)}</td>
        <td>
          <div class="bar-track"><span class="bar ${mode}" style="width:${width.toFixed(2)}%"></span></div>
        </td>
      </tr>`;
  }).join('');
}

function breakdownRows(rows) {
  const selected = uniqByName([
    ...systemicTop.slice(0, 6),
    ...tailTop.slice(0, 6),
  ]).slice(0, 12);
  const maxScore = Math.max(...selected.map((row) => row.weightedScore));

  return selected.map((row) => {
    const baseWidth = (row.upstreamCount / maxScore) * 100;
    const premiumWidth = (row.depthPremium / maxScore) * 100;
    return `
      <div class="break-row">
        <div class="break-label">
          <strong>${esc(shortName(row.name))}</strong>
          <span>${fmt(row.weightedScore)} total</span>
        </div>
        <div class="stack">
          <span class="base" style="width:${baseWidth.toFixed(2)}%"></span>
          <span class="premium" style="width:${premiumWidth.toFixed(2)}%"></span>
        </div>
        <div class="break-values">
          <span>기본 ${row.upstreamCount}</span>
          <span>프리미엄 ${fmt(row.depthPremium)}</span>
        </div>
      </div>`;
  }).join('');
}

function depthLadder() {
  const tiers = [
    ['1차 수탁사', '1.0x', '직접 관리 가능성이 상대적으로 높음'],
    ['2차 재수탁사', '1.5x', '계약/감사 가시성 약화 시작'],
    ['3차 재수탁사', '2.25x', '운영 통제와 사고 추적 난도 상승'],
    ['4차 이상', '3.0x cap', '숨은 꼬리 위험 구간'],
  ];
  return tiers.map(([title, multiplier, text], index) => `
    <div class="ladder-step">
      <div class="step-index">${index + 1}</div>
      <div>
        <strong>${esc(title)}</strong>
        <span>${esc(multiplier)}</span>
        <p>${esc(text)}</p>
      </div>
    </div>`).join('');
}

const sensitivitySummary = sensitivity ? `
  <div class="sensitivity">
    <span>민감도 분석</span>
    <strong>위탁 + 제3자 제공</strong>
    <p>원청 ${sensitivity.originCount}, 엣지 ${sensitivity.edgeCount}, 최고점 ${fmt(sensitivity.systemic[0].weightedScore)}. 범위는 넓어지지만 파싱 잡음도 같이 증가하므로 결론 지표는 위탁-only를 우선 사용한다.</p>
  </div>` : '';

const html = `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Depth-Weighted 재수탁 위험도</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --ink: #17202c;
      --muted: #637083;
      --line: #d9e0ea;
      --blue: #2568b8;
      --blue-soft: #e4effc;
      --orange: #cf5a33;
      --orange-soft: #fde5dc;
      --green: #16836e;
      --green-soft: #e0f3ee;
      --gray-soft: #eef2f6;
      --amber: #b7791f;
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
      padding: 32px 0 46px;
    }

    .hero {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 430px;
      gap: 22px;
      align-items: end;
      margin-bottom: 18px;
    }

    h1 {
      margin: 0 0 10px;
      font-size: 34px;
      line-height: 1.12;
      font-weight: 780;
    }

    .subtitle {
      margin: 0;
      max-width: 920px;
      color: var(--muted);
      font-size: 16px;
      line-height: 1.55;
    }

    .metrics {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }

    .metric {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 13px 14px;
    }

    .metric span {
      display: block;
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 5px;
    }

    .metric strong {
      display: block;
      font-size: 24px;
      line-height: 1;
      font-variant-numeric: tabular-nums;
    }

    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
    }

    .scatter-panel {
      padding: 18px;
      margin-bottom: 18px;
    }

    .section-head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 10px;
    }

    .section-head h2 {
      margin: 0;
      font-size: 20px;
      line-height: 1.2;
    }

    .section-head p {
      margin: 4px 0 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }

    .legend {
      display: flex;
      flex-wrap: wrap;
      justify-content: flex-end;
      gap: 8px;
      color: var(--muted);
      font-size: 12px;
    }

    .legend span {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 5px 9px;
      background: #fbfcfe;
      white-space: nowrap;
    }

    .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      display: inline-block;
    }

    .dot.orange { background: var(--orange); }
    .dot.blue { background: var(--blue); }
    .dot.green { background: var(--green); }

    .scatter-wrap {
      overflow-x: auto;
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }

    svg {
      display: block;
      width: 100%;
      min-width: 1060px;
      height: auto;
    }

    .quad { stroke: none; }
    .quad-tail { fill: #fff0e9; }
    .quad-systemic { fill: #ffe9df; }
    .quad-managed { fill: #eaf2fe; }
    .quad-low { fill: #f3f5f8; }

    .plot-border {
      fill: none;
      stroke: #8fa0b4;
      stroke-width: 1;
    }

    .cut-line {
      stroke: #9ca9b8;
      stroke-width: 1;
      stroke-dasharray: 6 6;
    }

    .quadrant-label .q-title {
      fill: #253244;
      font-size: 13px;
      font-weight: 760;
    }

    .quadrant-label .q-sub {
      fill: var(--muted);
      font-size: 11px;
    }

    .tick line {
      stroke: #8fa0b4;
      stroke-width: 1;
    }

    .tick text {
      fill: var(--muted);
      font-size: 11px;
      text-anchor: middle;
      font-variant-numeric: tabular-nums;
    }

    .axis-title {
      fill: #3a4657;
      font-size: 13px;
      font-weight: 720;
      text-anchor: middle;
    }

    .point circle {
      stroke: #ffffff;
      stroke-width: 1.6;
      opacity: 0.88;
    }

    .point-code {
      fill: #ffffff;
      font-size: 9px;
      font-weight: 820;
      text-anchor: middle;
      pointer-events: none;
      paint-order: stroke;
      stroke: rgba(0, 0, 0, 0.18);
      stroke-width: 1.4px;
      stroke-linejoin: round;
    }

    .point.hidden-tail circle { fill: var(--orange); }
    .point.systemic-deep circle { fill: #9b3f28; }
    .point.managed-hub circle { fill: var(--blue); }
    .point.watchlist circle { fill: #8792a2; }

    .label-rail .rail-box {
      fill: rgba(255, 255, 255, 0.9);
      stroke: var(--line);
      stroke-width: 1;
    }

    .rail-title {
      fill: #253244;
      font-size: 12px;
      font-weight: 780;
    }

    .rail-code {
      stroke: none;
    }

    .code-systemic { fill: var(--blue); }
    .code-tail { fill: var(--orange); }

    .rail-code-text {
      fill: #ffffff;
      font-size: 9px;
      font-weight: 820;
      text-anchor: middle;
    }

    .rail-name {
      fill: #202a38;
      font-size: 11px;
      font-weight: 700;
    }

    .rail-score {
      fill: var(--muted);
      font-size: 10px;
      font-weight: 700;
      text-anchor: end;
      font-variant-numeric: tabular-nums;
    }

    .lower-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
      align-items: start;
      margin-bottom: 18px;
    }

    .table-panel {
      overflow: hidden;
    }

    .panel-head {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      padding: 15px 17px;
      border-bottom: 1px solid var(--line);
    }

    .panel-head h2 {
      margin: 0;
      font-size: 18px;
      line-height: 1.2;
    }

    .panel-head span {
      color: var(--muted);
      font-size: 12px;
      white-space: nowrap;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
    }

    th, td {
      border-bottom: 1px solid #edf1f5;
      padding: 10px;
      font-size: 13px;
      vertical-align: middle;
    }

    th {
      color: var(--muted);
      background: #fbfcfe;
      font-size: 11px;
      text-align: right;
      font-weight: 740;
    }

    th:first-child, td:first-child { width: 42px; text-align: center; }
    th:nth-child(2), td:nth-child(2) { width: 42%; text-align: left; }
    th:nth-child(3), td:nth-child(3) { width: 78px; }
    td.num { text-align: right; font-variant-numeric: tabular-nums; }

    .rank {
      color: var(--muted);
      font-weight: 760;
    }

    .name {
      font-weight: 760;
      line-height: 1.15;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .micro {
      color: var(--muted);
      font-size: 11px;
      margin-top: 4px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .bar-track {
      height: 7px;
      border-radius: 999px;
      background: #edf1f5;
      overflow: hidden;
    }

    .bar {
      display: block;
      height: 100%;
      border-radius: 999px;
    }

    .bar.hub { background: var(--blue); }
    .bar.tail { background: var(--orange); }

    .breakdown-panel {
      padding: 17px;
      margin-bottom: 18px;
    }

    .breakdown-layout {
      display: grid;
      grid-template-columns: 1fr 390px;
      gap: 18px;
      align-items: stretch;
      margin-top: 12px;
    }

    .break-row {
      display: grid;
      grid-template-columns: 190px minmax(0, 1fr) 170px;
      gap: 12px;
      align-items: center;
      padding: 9px 0;
      border-bottom: 1px solid #edf1f5;
    }

    .break-label strong {
      display: block;
      font-size: 13px;
      line-height: 1.15;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .break-label span, .break-values span {
      color: var(--muted);
      font-size: 11px;
    }

    .break-values {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      font-variant-numeric: tabular-nums;
    }

    .stack {
      display: flex;
      height: 13px;
      background: #edf1f5;
      border-radius: 999px;
      overflow: hidden;
    }

    .stack .base { background: var(--blue); }
    .stack .premium { background: var(--orange); }

    .ladder {
      display: grid;
      grid-template-columns: 1fr;
      gap: 9px;
    }

    .ladder-step {
      display: grid;
      grid-template-columns: 36px 1fr;
      gap: 10px;
      align-items: start;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
      background: #fbfcfe;
    }

    .step-index {
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: var(--orange);
      color: #fff;
      display: grid;
      place-items: center;
      font-weight: 780;
      font-size: 13px;
    }

    .ladder-step strong {
      display: inline-block;
      font-size: 13px;
      margin-right: 8px;
    }

    .ladder-step span {
      color: var(--orange);
      font-weight: 780;
      font-size: 13px;
    }

    .ladder-step p {
      margin: 4px 0 0;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.35;
    }

    .notes {
      display: grid;
      grid-template-columns: 1.1fr 0.9fr;
      gap: 18px;
    }

    .note {
      padding: 16px 18px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.55;
    }

    .note strong {
      color: var(--ink);
    }

    .sensitivity span {
      display: block;
      color: var(--muted);
      font-size: 12px;
      font-weight: 760;
      text-transform: uppercase;
      margin-bottom: 5px;
    }

    .sensitivity strong {
      display: block;
      color: var(--ink);
      font-size: 15px;
      margin-bottom: 4px;
    }

    .sensitivity p {
      margin: 0;
      color: var(--muted);
    }

    @media (max-width: 1120px) {
      main { width: min(100vw - 28px, 920px); }
      .hero, .lower-grid, .breakdown-layout, .notes { grid-template-columns: 1fr; }
      .metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }

    @media (max-width: 680px) {
      main { width: calc(100vw - 20px); padding-top: 22px; }
      h1 { font-size: 27px; }
      .metrics { grid-template-columns: 1fr; }
      .section-head { display: block; }
      .legend { justify-content: flex-start; margin-top: 10px; }
      .break-row { grid-template-columns: 1fr; gap: 7px; }
      th:nth-child(4), td:nth-child(4) { display: none; }
      th:nth-child(2), td:nth-child(2) { width: auto; }
    }
  </style>
</head>
<body>
  <main>
    <section class="hero">
      <div>
        <h1>Depth-Weighted 재수탁 위험도</h1>
        <p class="subtitle">네트워크가 얼마나 복잡한지를 넘어서, 직접 관리되는 허브와 깊은 곳의 숨은 꼬리 위험을 분리해 본다. X축은 직접계약 원청 수, Y축은 N차 깊이 때문에 추가된 위험 프리미엄이다.</p>
      </div>
      <div class="metrics">
        <div class="metric"><span>원청 노드</span><strong>${primary.originCount}</strong></div>
        <div class="metric"><span>위탁 엣지</span><strong>${primary.edgeCount}</strong></div>
        <div class="metric"><span>최고 점수</span><strong>${fmt(systemicTop[0].weightedScore)}</strong></div>
      </div>
    </section>

    <section class="panel scatter-panel">
      <div class="section-head">
        <div>
          <h2>사분면 산점도</h2>
          <p>버블 크기는 상위원청 수, 색상은 위험군을 나타낸다. 결론용 기준은 위탁-only 데이터다.</p>
        </div>
        <div class="legend">
          <span><i class="dot orange"></i>Hidden Tail</span>
          <span><i class="dot blue"></i>Managed Hub</span>
          <span><i class="dot green"></i>오른쪽 코드 목록으로 라벨 분리</span>
        </div>
      </div>
      <div class="scatter-wrap">
        ${scatterSvg}
      </div>
    </section>

    <section class="lower-grid">
      <div class="panel table-panel">
        <div class="panel-head">
          <h2>Systemic Hubs</h2>
          <span>전체 가중 점수</span>
        </div>
        <table>
          <thead><tr><th>#</th><th>업체</th><th>점수</th><th>상대 크기</th></tr></thead>
          <tbody>${rankRows(systemicTop, 'hub')}</tbody>
        </table>
      </div>

      <div class="panel table-panel">
        <div class="panel-head">
          <h2>Hidden Tail Risk</h2>
          <span>직접계약 5곳 이하</span>
        </div>
        <table>
          <thead><tr><th>#</th><th>업체</th><th>점수</th><th>상대 크기</th></tr></thead>
          <tbody>${rankRows(tailTop, 'tail')}</tbody>
        </table>
      </div>
    </section>

    <section class="panel breakdown-panel">
      <div class="section-head">
        <div>
          <h2>점수 분해와 깊이 사다리</h2>
          <p>총점은 기본 영향권과 깊이 프리미엄으로 분해된다. 깊어질수록 원청의 실질 통제와 사고 추적이 어려워진다는 가정을 반영한다.</p>
        </div>
        <div class="legend">
          <span><i class="dot blue"></i>기본 영향권</span>
          <span><i class="dot orange"></i>깊이 프리미엄</span>
        </div>
      </div>
      <div class="breakdown-layout">
        <div>${breakdownRows()}</div>
        <div class="ladder">${depthLadder()}</div>
      </div>
    </section>

    <section class="notes">
      <div class="panel note">
        <strong>핵심 해석:</strong> 많이 연결된 업체는 systemic hub이고, 직접계약은 적지만 깊은 경로에서 반복 등장하는 업체는 hidden tail risk다. 이 점수는 실제 취약점 확정이 아니라, N차 위탁 구조에서 관리/감독/검증 가시성이 약해진다는 가정을 수치화한 노출 위험도다.
      </div>
      <div class="panel note">
        ${sensitivitySummary}
      </div>
    </section>
  </main>
</body>
</html>`;

fs.writeFileSync(outputPath, html, 'utf8');
console.log(`Wrote ${path.relative(root, outputPath)}`);

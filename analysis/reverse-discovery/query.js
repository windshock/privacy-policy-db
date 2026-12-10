const fs = require('fs');
const path = require('path');
const { canonicalName } = require('../../scripts/lib/companyName');

const root = path.join(__dirname, '../..');
const parsed = JSON.parse(fs.readFileSync(path.join(root, 'docs/flow-map/parsed_all_policies_v3.json'), 'utf8'));
const target = canonicalName(process.argv[2] || 'SK플래닛');
if (!target) throw new Error('Company name required');

const incoming = [];
const outgoing = [];
const evidenceCache = new Map();
function sourceEvidence(rawPath, rawName) {
  if (!fs.existsSync(rawPath)) return { source_url: null, quote: null };
  if (!evidenceCache.has(rawPath)) evidenceCache.set(rawPath, fs.readFileSync(rawPath, 'utf8'));
  const lines = evidenceCache.get(rawPath).split(/\r?\n/);
  const url = lines.find(line => line.startsWith('SOURCE URL:'));
  const candidates = [rawName, canonicalName(rawName)].filter(Boolean);
  const quote = lines.find(line => candidates.some(name => line.includes(name)) && !line.startsWith('COMPANY:'));
  return { source_url: url ? url.slice('SOURCE URL:'.length).trim() : null,
    quote: quote ? quote.trim().slice(0, 500) : null };
}
for (const policy of parsed) {
  const origin = canonicalName(policy.company_name);
  if (!origin) continue;
  for (const [kind, items, key] of [
    ['outsourcing', policy.data_outsourcing || [], 'trustee'],
    ['third_party_provision', policy.third_party_provision || [], 'recipient'],
  ]) {
    for (const item of items) {
      const destination = canonicalName(item[key]);
      if (!destination || origin === destination) continue;
      const rawPath = path.join(root, 'data/domain-resolution/policies', policy.source_file || `${policy.company_name}.txt`);
      const source = sourceEvidence(rawPath, item[key]);
      const entry = {
        from: origin, to: destination, kind, task: item.task || null,
        evidence: { source_file: policy.source_file || null, raw_path: fs.existsSync(rawPath) ? path.relative(root, rawPath) : null,
          source_url: source.source_url, quote: source.quote, status: 'parsed_candidate' },
      };
      if (destination === target) incoming.push(entry);
      if (origin === target) outgoing.push(entry);
    }
  }
}
function unique(rows) {
  return [...new Map(rows.map(row => [JSON.stringify([row.from, row.to, row.kind, row.task]), row])).values()];
}
const servicesPath = path.join(root, 'case-studies/skplanet/services.json');
const services = target === 'SK플래닛' && fs.existsSync(servicesPath)
  ? JSON.parse(fs.readFileSync(servicesPath, 'utf8')) : [];
const result = { query: target, scope: 'public_source_candidates', incoming: unique(incoming), outgoing: unique(outgoing), services };
const format = process.argv.includes('--format') ? process.argv[process.argv.indexOf('--format') + 1] : 'json';
if (format === 'json') console.log(JSON.stringify(result, null, 2));
else if (format === 'csv') {
  const escape = value => `"${String(value ?? '').replace(/"/g, '""')}"`;
  console.log('direction,from,to,kind,task,raw_path');
  for (const [direction, rows] of [['incoming', result.incoming], ['outgoing', result.outgoing]])
    for (const row of rows) console.log([direction, row.from, row.to, row.kind, row.task, row.evidence.raw_path].map(escape).join(','));
} else if (format === 'md') {
  console.log(`# ${target} 공개자료 관계 후보\n\n원문 재검증 전 자동 파싱 결과. 제3자 제공은 수탁과 별도 분류한다.\n`);
  for (const [heading, rows] of [['유입', result.incoming], ['유출', result.outgoing]]) {
    console.log(`## ${heading} (${rows.length})\n\n| 원천 | 대상 | 유형 | 업무 | 원문 |\n|---|---|---|---|---|`);
    for (const row of rows) console.log(`| ${row.from} | ${row.to} | ${row.kind} | ${(row.task || '').replace(/\|/g, '/')} | ${row.evidence.raw_path || '미확보'} |`);
  }
  console.log(`\n## 서비스 후보 (${services.length})\n\n| ID | 서비스 | 근거 등급 | 상태 |\n|---|---|---|---|`);
  for (const service of services) console.log(`| ${service.id} | ${service.name} | ${service.evidence_class} | ${service.status} |`);
} else throw new Error(`Unsupported format: ${format}`);

// Union two vetted trustee files (table + phase2) by source_file, dedup trustees.
const fs = require('fs');
const path = require('path');
const ROOT = path.join(__dirname, '..');
const FLOW = path.join(ROOT, 'docs/flow-map');

const norm = (s) => String(s || '').replace(/㈜|\(주\)|주식회사|유한회사|\(유\)/g, '').replace(/\s+/g, '').toLowerCase();
const fkey = (c) => norm(c.source_file || c.company);

const a = JSON.parse(fs.readFileSync(path.join(FLOW, 'deep_extracted_trustees.vetted.table.json'), 'utf8'));
const b = JSON.parse(fs.readFileSync(path.join(FLOW, 'deep_extracted_trustees.vetted.phase2.json'), 'utf8'));

const byKey = new Map();
function add(company) {
  const k = fkey(company);
  if (!byKey.has(k)) byKey.set(k, { company: company.company, source_file: company.source_file, trustees: [] });
  const entry = byKey.get(k);
  const seen = new Set(entry.trustees.map((t) => norm(t.trustee)));
  for (const t of company.trustees) {
    const nk = norm(t.trustee);
    if (seen.has(nk)) continue;
    seen.add(nk);
    entry.trustees.push(t);
  }
}
for (const c of a.results) add(c);
for (const c of b.results) add(c);

const results = [...byKey.values()].map((c) => ({ ...c, recovered_count: c.trustees.length }))
  .filter((c) => c.recovered_count > 0)
  .sort((x, y) => y.recovered_count - x.recovered_count);
const trustee_count = results.reduce((s, c) => s + c.recovered_count, 0);

const out = {
  generated_at: new Date().toISOString(),
  source: 'table + phase2 combined',
  company_count: results.length,
  trustee_count,
  results,
};
fs.writeFileSync(path.join(FLOW, 'deep_extracted_trustees.vetted.json'), JSON.stringify(out, null, 2), 'utf8');
console.log(`Combined: ${results.length} companies / ${trustee_count} trustees -> deep_extracted_trustees.vetted.json`);

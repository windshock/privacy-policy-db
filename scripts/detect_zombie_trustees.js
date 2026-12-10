const fs = require('fs');
const path = require('path');
const dns = require('dns').promises;

const ROOT = path.join(__dirname, '..');
const FLOW = path.join(ROOT, 'docs/flow-map');
const DOMAINS_IN = path.join(FLOW, 'deep_extracted_trustees.domains.json'); // [{name, domain|null, note?}]
const OUT = path.join(FLOW, 'deep_extracted_trustees.zombies.json');

const CONCURRENCY = 16;

// A domain is a confirmed zombie only when every DNS record type returns
// NXDOMAIN/no-data — i.e. the name genuinely does not resolve. Transient
// failures (SERVFAIL, timeout) are reported as "unresolved", never "zombie".
async function liveness(domain) {
  if (!domain) return { status: 'unmapped', codes: [] };
  const probes = ['resolveNs', 'resolveSoa', 'resolve', 'resolve6', 'resolveMx'];
  const codes = [];
  let alive = false;
  for (const probe of probes) {
    try {
      const r = await dns[probe](domain);
      if (r && (Array.isArray(r) ? r.length : true)) { alive = true; break; }
    } catch (e) {
      codes.push(e.code);
    }
  }
  if (alive) return { status: 'alive', codes };
  const allNx = codes.length > 0 && codes.every((c) => c === 'ENOTFOUND' || c === 'ENODATA');
  const hardNx = codes.includes('ENOTFOUND');
  return { status: allNx && hardNx ? 'zombie' : 'unresolved', codes };
}

async function mapLimit(items, limit, fn) {
  const out = new Array(items.length);
  let i = 0;
  const workers = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (i < items.length) {
      const idx = i++;
      out[idx] = await fn(items[idx], idx);
    }
  });
  await Promise.all(workers);
  return out;
}

async function main() {
  const inPath = process.argv[2] ? path.resolve(process.argv[2]) : DOMAINS_IN;
  const rows = JSON.parse(fs.readFileSync(inPath, 'utf8'));

  const results = await mapLimit(rows, CONCURRENCY, async (row) => {
    const domain = row.domain ? String(row.domain).trim().replace(/^https?:\/\//, '').replace(/\/.*$/, '').toLowerCase() : null;
    const dnsInfo = await liveness(domain);
    return { name: row.name, domain: domain || null, status: dnsInfo.status, dns_codes: dnsInfo.codes, note: row.note || '' };
  });

  const stats = { alive: 0, zombie: 0, unresolved: 0, unmapped: 0 };
  for (const r of results) stats[r.status]++;

  const zombies = results.filter((r) => r.status === 'zombie').map((r) => ({ name: r.name, domain: r.domain }));

  const out = {
    generated_at: new Date().toISOString(),
    source: path.relative(ROOT, inPath),
    total: results.length,
    stats,
    zombies,
    results,
  };
  fs.writeFileSync(OUT, JSON.stringify(out, null, 2), 'utf8');

  console.log(JSON.stringify(stats, null, 2));
  console.log(`\nZombie trustees (${zombies.length}):`);
  for (const z of zombies) console.log(`  ${z.name} (${z.domain})`);
  console.log(`\nOutput: ${path.relative(ROOT, OUT)}`);
}

main().catch((e) => { console.error(e.stack || e.message); process.exit(1); });

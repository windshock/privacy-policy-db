const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const FLOW = path.join(ROOT, 'docs/flow-map');
const PARSED = path.join(FLOW, 'parsed_all_policies_v3.json');
const VETTED = path.join(FLOW, 'deep_extracted_trustees.vetted.json');
const ZOMBIES = path.join(FLOW, 'deep_extracted_trustees.zombies.json');

const norm = (s) => String(s || '').replace(/㈜|\(주\)|주식회사|유한회사|\(유\)/g, '').replace(/\s+/g, '').replace(/\.txt$/i, '').toLowerCase();
const normFile = (s) => String(s || '').replace(/\.txt$/i, '').replace(/\s+/g, '').toLowerCase();

function main() {
  const apply = process.argv.includes('--apply');
  const parsed = JSON.parse(fs.readFileSync(PARSED, 'utf8'));
  const vetted = JSON.parse(fs.readFileSync(VETTED, 'utf8'));
  const zdata = JSON.parse(fs.readFileSync(ZOMBIES, 'utf8'));

  // trustee name -> { domain, status }
  const dnsByName = new Map();
  for (const r of zdata.results) dnsByName.set(norm(r.name), { domain: r.domain, status: r.status });

  // index parsed records by source_file and by company_name
  const byFile = new Map();
  const byName = new Map();
  for (const rec of parsed) {
    if (rec.source_file) byFile.set(normFile(rec.source_file), rec);
    if (rec.company_name) byName.set(norm(rec.company_name), rec);
  }

  const stats = { companies: 0, matched: 0, unmatched: 0, trustees_added: 0, zombies_added: 0, dupes_skipped: 0 };
  const unmatched = [];

  for (const company of vetted.results) {
    stats.companies++;
    let rec = (company.source_file && byFile.get(normFile(company.source_file))) || byName.get(norm(company.company));
    if (!rec) { stats.unmatched++; unmatched.push(company.company); continue; }
    stats.matched++;

    if (!Array.isArray(rec.data_outsourcing)) rec.data_outsourcing = [];
    const existing = new Set(rec.data_outsourcing.map((e) => norm(e.trustee)));

    for (const t of company.trustees) {
      const key = norm(t.trustee);
      const dns = dnsByName.get(key) || {};
      
      // Check if already exists in rec.data_outsourcing
      const existingEntry = rec.data_outsourcing.find((e) => norm(e.trustee) === key);
      
      if (existingEntry) {
        stats.dupes_skipped++;
        if (dns.domain) {
          existingEntry.domain = dns.domain;
          existingEntry.dns_status = dns.status || 'unmapped';
          const wasZombie = existingEntry.zombie;
          existingEntry.zombie = dns.status === 'zombie';
          if (existingEntry.zombie && !wasZombie) {
            stats.zombies_added++;
          }
          if (!existingEntry.recovered_by) {
            existingEntry.recovered_by = 'deep-extract-update';
          }
        }
        continue;
      }
      
      const entry = {
        trustee: t.trustee,
        task: t.task || '',
        domain: dns.domain || null,
        zombie: dns.status === 'zombie',
        dns_status: dns.status || 'unmapped',
        recovered_by: 'deep-extract',
      };
      rec.data_outsourcing.push(entry);
      stats.trustees_added++;
      if (entry.zombie) stats.zombies_added++;
    }
  }

  console.log(JSON.stringify(stats, null, 2));
  if (unmatched.length) console.log('\nUnmatched companies:', unmatched.join(', '));

  if (apply) {
    const backup = PARSED.replace(/\.json$/, `.bak.json`);
    if (!fs.existsSync(backup)) fs.copyFileSync(PARSED, backup);
    fs.writeFileSync(PARSED, JSON.stringify(parsed, null, 2), 'utf8');
    console.log(`\nApplied. Backup: ${path.relative(ROOT, backup)}`);
  } else {
    console.log('\nDRY RUN (no write). Re-run with --apply to write parsed_all_policies_v3.json.');
  }
}

main();

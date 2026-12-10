const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const root = path.join(__dirname, '..');
const [sourcePath, sourceUrl, company, effectiveAt = ''] = process.argv.slice(2);
if (!sourcePath || !sourceUrl || !company) {
  console.error('Usage: node collectors/snapshot.js <policy.txt> <source-url> <company> [effective-date]');
  process.exit(2);
}
const content = fs.readFileSync(sourcePath);
const hash = crypto.createHash('sha256').update(content).digest('hex');
const destination = path.join(root, 'data/snapshots', hash.slice(0, 2), `${hash}.txt`);
fs.mkdirSync(path.dirname(destination), { recursive: true });
if (!fs.existsSync(destination)) fs.writeFileSync(destination, content, { flag: 'wx' });
const record = { company, source_url: sourceUrl, effective_at: effectiveAt || null,
  collected_at: new Date().toISOString(), sha256: hash, raw_path: path.relative(root, destination) };
const manifest = path.join(root, 'data/snapshots/manifest.jsonl');
fs.appendFileSync(manifest, JSON.stringify(record) + '\n');
console.log(JSON.stringify(record, null, 2));

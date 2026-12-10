const fs = require('fs');
const path = require('path');

const dataDir = '/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution';
const missingFile = path.join(dataDir, 'missing_policies.json');

const missing = JSON.parse(fs.readFileSync(missingFile, 'utf8'));

const batchSize = 50;
let batchCount = 0;

for (let i = 0; i < missing.length; i += batchSize) {
  batchCount++;
  const batch = missing.slice(i, i + batchSize);
  fs.writeFileSync(path.join(dataDir, `policy_batch_${batchCount}.json`), JSON.stringify(batch, null, 2));
}

console.log(`Created ${batchCount} batches.`);

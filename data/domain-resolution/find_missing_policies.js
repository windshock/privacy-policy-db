const fs = require('fs');
const path = require('path');

const dataDir = '/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution';
const resultsPath = path.join(dataDir, 'results.json');
const policiesDir = path.join(dataDir, 'policies');

const results = JSON.parse(fs.readFileSync(resultsPath, 'utf8'));
const missing = [];

for (const item of results) {
  const policyFile = path.join(policiesDir, `${item.company}.txt`);
  if (!fs.existsSync(policyFile)) {
    missing.push({
      company: item.company,
      domain: item.domain
    });
  }
}

fs.writeFileSync(path.join(dataDir, 'missing_policies.json'), JSON.stringify(missing, null, 2));
console.log(`Total companies: ${results.length}`);
console.log(`Missing policies: ${missing.length}`);

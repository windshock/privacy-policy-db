const fs = require('fs');
const path = require('path');

const dataDir = path.join(__dirname, '../data/domain-resolution');
const docsDir = path.join(__dirname, '../docs/flow-map');
const policiesDir = path.join(dataDir, 'policies');

// All JSON files that were used for fetching
const fetchFiles = [
  path.join(dataDir, 'policy_batch_7.json'),
  path.join(docsDir, 'missing_tier_n_batch_1.json'),
  path.join(docsDir, 'missing_tier_n_batch_2.json'),
  path.join(docsDir, 'missing_tier_n_batch_3.json'),
  path.join(docsDir, 'missing_batch_extra_1.json'),
  path.join(docsDir, 'missing_batch_extra_2.json'),
  path.join(docsDir, 'missing_batch_extra_3.json'),
  path.join(docsDir, 'missing_batch_extra_4.json'),
  path.join(docsDir, 'missing_batch_extra_5.json'),
  path.join(docsDir, 'missing_batch_extra_6.json'),
  path.join(docsDir, 'missing_batch_extra_7.json'),
  path.join(docsDir, 'missing_batch_extra_8.json'),
  path.join(docsDir, 'missing_batch_extra_9.json'),
  path.join(docsDir, 'missing_batch_extra_10.json'),
];

let allTried = new Set();
for (const file of fetchFiles) {
  if (fs.existsSync(file)) {
    const arr = JSON.parse(fs.readFileSync(file, 'utf8'));
    arr.forEach(item => {
      if (item.company) allTried.add(item.company);
      if (item.name) allTried.add(item.name);
    });
  }
}

const existingFiles = new Set(fs.readdirSync(policiesDir).map(f => f.replace('.txt', '')));

let missingAgain = [];
for (const t of allTried) {
  if (!existingFiles.has(t)) {
    missingAgain.push({ company: t });
  }
}

fs.writeFileSync(path.join(docsDir, 'missing_354.json'), JSON.stringify(missingAgain, null, 2));
console.log(`기존에 수집 시도했으나 현재 누락된(가짜로 판명되어 삭제된) 기업 수: ${missingAgain.length}개`);

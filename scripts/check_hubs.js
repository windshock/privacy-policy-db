const fs = require('fs');
const path = require('path');

const data = JSON.parse(fs.readFileSync(path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json'), 'utf8'));

const inDegree = {};

data.forEach(policy => {
  const targets = new Set([
    ...policy.data_outsourcing.map(o => o.trustee),
    ...policy.third_party_provision.map(t => t.recipient)
  ]);
  
  targets.forEach(t => {
    const cleanT = t.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim();
    if (!cleanT) return;
    inDegree[cleanT] = (inDegree[cleanT] || 0) + 1;
  });
});

const sorted = Object.entries(inDegree).sort((a, b) => b[1] - a[1]);

const reds = sorted.filter(x => x[1] >= 30);
const purples = sorted.filter(x => x[1] >= 10 && x[1] < 30);

console.log('--- 붉은색 노드 (30곳 이상 위탁받는 초대형 허브) ---');
console.log(`총 ${reds.length}개:`);
reds.forEach(r => console.log(`${r[0]}: ${r[1]}`));

console.log('\n--- 보라색 노드 (10~29곳 위탁받는 대형 허브) ---');
console.log(`총 ${purples.length}개:`);
purples.slice(0, 15).forEach(p => console.log(`${p[0]}: ${p[1]}`));
if (purples.length > 15) console.log(`...외 ${purples.length - 15}개`);

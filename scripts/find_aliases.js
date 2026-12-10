const fs = require('fs');
const path = require('path');

const jsonPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const data = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));

const counts = {};

for (const company of data) {
  const allTargets = [
    ...company.data_outsourcing.map(o => o.trustee),
    ...company.third_party_provision.map(t => t.recipient)
  ];
  
  for (const target of allTargets) {
    counts[target] = (counts[target] || 0) + 1;
  }
}

const sorted = Object.entries(counts).sort((a, b) => b[1] - a[1]);

let outStr = "=== 전체 수탁사/제3자 빈도 목록 ===\n";
for (let i = 0; i < Math.min(500, sorted.length); i++) {
  outStr += `${i+1}. ${sorted[i][0]} : ${sorted[i][1]}회\n`;
}

fs.writeFileSync(path.join(__dirname, '../docs/flow-map/all_aliases.txt'), outStr, 'utf8');
console.log("Extracted top 500 to all_aliases.txt");

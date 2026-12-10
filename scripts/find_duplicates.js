const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const outputPath = path.join(__dirname, '../docs/flow-map/top_extracted_companies.txt');

const data = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

const targetCounts = {};
for (const company of data) {
  const allTargets = [
    ...company.data_outsourcing.map(o => o.trustee),
    ...company.third_party_provision.map(t => t.recipient)
  ];
  for (let target of allTargets) {
    targetCounts[target] = (targetCounts[target] || 0) + 1;
  }
}

// 추출된 전체 기업명 배열 및 횟수 정렬
const sortedTargets = Object.keys(targetCounts).map(name => ({
  name,
  count: targetCounts[name]
})).sort((a, b) => b.count - a.count);

// 상위 300개만 출력
const output = sortedTargets.slice(0, 300).map(t => `${t.name} (${t.count}번 언급)`).join('\n');
fs.writeFileSync(outputPath, output, 'utf8');

console.log(`Top 300 extracted companies saved to ${outputPath}`);

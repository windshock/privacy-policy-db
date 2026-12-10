const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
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

const sortedTargets = Object.keys(targetCounts).map(name => ({
  name,
  count: targetCounts[name]
})).sort((a, b) => b.count - a.count);

// 상위 500개 중 유사/포함 관계가 있는 기업명 찾기
const topTargets = sortedTargets.slice(0, 500);
const suspectedDuplicates = [];

for (let i = 0; i < topTargets.length; i++) {
  for (let j = i + 1; j < topTargets.length; j++) {
    const nameA = topTargets[i].name;
    const nameB = topTargets[j].name;
    const cleanA = nameA.replace(/\(주\)/g, '').replace(/주식회사/g, '').replace(/\s/g, '').toLowerCase();
    const cleanB = nameB.replace(/\(주\)/g, '').replace(/주식회사/g, '').replace(/\s/g, '').toLowerCase();
    
    // 두 문자열이 서로 포함관계이거나, 길이가 3 이상인데 완전히 같으면 중복 의심
    if (cleanA.length >= 2 && cleanB.length >= 2) {
      if (cleanA.includes(cleanB) || cleanB.includes(cleanA)) {
        // 이미 alias로 잡힌 흔한 접두어 제외 (카카오페이/카카오, 네이버페이/네이버 등)
        if (cleanA === '카카오' || cleanB === '카카오' || cleanA === '네이버' || cleanB === '네이버') continue;
        suspectedDuplicates.push(`${nameA} (${topTargets[i].count}) <---> ${nameB} (${topTargets[j].count})`);
      }
    }
  }
}

fs.writeFileSync(path.join(__dirname, '../docs/flow-map/suspected_duplicates.txt'), suspectedDuplicates.join('\n'));
console.log(`Found ${suspectedDuplicates.length} suspected duplicate pairs.`);

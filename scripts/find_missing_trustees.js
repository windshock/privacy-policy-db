const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const aliasesPath = path.join(__dirname, '../docs/flow-map/all_aliases.txt');
const outputPath = path.join(__dirname, '../docs/flow-map/missing_trustees.json');

const parsedData = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

// 이미 수집된 기업명 정규화 세트 구축 (띄어쓰기, (주) 제거)
const collectedSet = new Set(
  parsedData.map(p => p.company_name.replace(/\s/g, '').replace(/\(주\)/g, '').replace(/주식회사/g, '').toLowerCase())
);

const aliasesText = fs.readFileSync(aliasesPath, 'utf8');
const lines = aliasesText.split('\n').slice(1, 151); // 상위 150개만 대상

const missingTrustees = [];

for (const line of lines) {
  if (!line.trim()) continue;
  const match = line.match(/^\d+\.\s+(.*?)\s+:\s+(\d+)회/);
  if (match) {
    const rawName = match[1];
    const count = parseInt(match[2], 10);
    const cleanName = rawName.replace(/\s/g, '').replace(/\(주\)/g, '').replace(/주식회사/g, '').toLowerCase();
    
    // 수집된 명단에 포함되는지 교차 검증
    let isCollected = false;
    for (const collected of collectedSet) {
       // KCB, 나이스 같은 약어나 포함 관계 처리
       if (collected.includes(cleanName) || cleanName.includes(collected)) {
           isCollected = true;
           break;
       }
    }
    
    // AWS 등 특수한 이름 매칭 예외 처리
    if (cleanName === 'aws' || cleanName === 'amazon') {
      isCollected = Array.from(collectedSet).some(c => c.includes('아마존'));
    }
    
    if (!isCollected) {
       missingTrustees.push({ name: rawName, count: count });
    }
  }
}

console.log(`총 ${missingTrustees.length}개의 상위 수탁사 방침이 누락되어 있습니다.`);
console.log(missingTrustees.map(m => `- ${m.name} (${m.count}곳 연결)`).join('\n'));

fs.writeFileSync(outputPath, JSON.stringify(missingTrustees, null, 2), 'utf8');

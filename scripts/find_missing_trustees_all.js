const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const aliasesPath = path.join(__dirname, '../docs/flow-map/all_aliases.txt');
const outputPath = path.join(__dirname, '../docs/flow-map/missing_trustees_all.json');

const parsedData = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

// 이미 수집된 기업명 정규화 세트
const collectedSet = new Set(
  parsedData.map(p => p.company_name.replace(/\s/g, '').replace(/\(주\)/g, '').replace(/주식회사/g, '').toLowerCase())
);

const aliasesText = fs.readFileSync(aliasesPath, 'utf8');
const lines = aliasesText.split('\n').slice(1); // 첫 줄(헤더) 제외하고 전부 대상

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
       if (collected.includes(cleanName) || cleanName.includes(collected)) {
           isCollected = true;
           break;
       }
    }
    
    // 특수 매칭
    if (cleanName === 'aws' || cleanName === 'amazon') {
      isCollected = Array.from(collectedSet).some(c => c.includes('아마존'));
    }
    
    if (!isCollected) {
       missingTrustees.push({ name: rawName, count: count });
    }
  }
}

console.log(`전체 수탁사 중 총 ${missingTrustees.length}개의 방침이 누락되어 있습니다.`);

// 상위 133개는 이미 batch 1~10으로 돌고 있으므로 제외하고, 그 뒤의 나머지 기업들만 별도 배치로 나눔
const remainingTrustees = missingTrustees.slice(133);
console.log(`기존 작업 중인 133개를 제외한 나머지: ${remainingTrustees.length}개`);

fs.writeFileSync(outputPath, JSON.stringify(remainingTrustees, null, 2), 'utf8');

// 추가 배치를 10개로 쪼갬
const batchSize = Math.ceil(remainingTrustees.length / 10);
for(let i=0; i<10; i++){
    const batch = remainingTrustees.slice(i*batchSize, (i+1)*batchSize);
    if(batch.length > 0) {
        fs.writeFileSync(path.join(__dirname, `../docs/flow-map/missing_batch_extra_${i+1}.json`), JSON.stringify(batch));
    }
}

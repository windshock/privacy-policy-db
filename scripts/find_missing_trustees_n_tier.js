const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const outputPath = path.join(__dirname, '../docs/flow-map/missing_tier_n.json');

const parsedData = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

// 1. 이미 방침을 수집 완료한 기업 목록
const collectedSet = new Set(
  parsedData.map(p => p.company_name.replace(/\s/g, '').replace(/\(주\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').toLowerCase())
);

// 2. 전체 언급된 타겟 중 미수집 기업 추출
const targetCounts = {};
for (const company of parsedData) {
  const allTargets = [
    ...company.data_outsourcing.map(o => o.trustee),
    ...company.third_party_provision.map(t => t.recipient)
  ];
  
  for (const target of allTargets) {
    const cleanTarget = target.replace(/\s/g, '').replace(/\(주\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').toLowerCase();
    
    // 단순 노이즈(법령, 일반명사 등) 제거
    if (cleanTarget.length < 2 || cleanTarget.includes('개인정보') || cleanTarget.includes('법령') || cleanTarget.includes('목적')) continue;
    
    // 수집 여부 판별
    let isCollected = false;
    for (const collected of collectedSet) {
       // KCB, 나이스 등 약어/포함 관계
       if (collected.includes(cleanTarget) || cleanTarget.includes(collected)) {
           isCollected = true;
           break;
       }
    }
    
    // 외산 클라우드 특수 매칭
    if (cleanTarget === 'aws' || cleanTarget === 'amazon') {
      isCollected = Array.from(collectedSet).some(c => c.includes('아마존'));
    }
    if (cleanTarget === 'gcp') isCollected = Array.from(collectedSet).some(c => c.includes('구글'));
    if (cleanTarget === 'azure') isCollected = Array.from(collectedSet).some(c => c.includes('마이크로소프트'));
    
    if (!isCollected) {
       if (!targetCounts[target]) targetCounts[target] = 0;
       targetCounts[target] += 1;
    }
  }
}

// 3. 집계 및 2회 이상 언급된 N차 수탁사만 필터링
const missingTrustees = Object.keys(targetCounts).map(name => ({
  company: name,
  count: targetCounts[name]
}));

missingTrustees.sort((a, b) => b.count - a.count);
const filteredMissing = missingTrustees.filter(t => t.count >= 2);

console.log(`새롭게 발견된 미수집 N차 수탁사: ${filteredMissing.length}개 (2회 이상 언급 기준)`);

fs.writeFileSync(outputPath, JSON.stringify(filteredMissing, null, 2), 'utf8');

// 에이전트용 배치 분할 (5개 배치)
const batchSize = Math.ceil(filteredMissing.length / 5);
for(let i=0; i<5; i++){
    const batch = filteredMissing.slice(i*batchSize, (i+1)*batchSize);
    if(batch.length > 0) {
        fs.writeFileSync(path.join(__dirname, `../docs/flow-map/missing_tier_n_batch_${i+1}.json`), JSON.stringify(batch));
    }
}

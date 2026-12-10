const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const data = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

// 1. 이미 방침을 수집 완료한 기업 목록 (1017개)
const collectedSet = new Set(
  data.map(p => p.company_name.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim())
);

// 2. 1017개 방침에서 언급된 전체 타겟 추출 및 카운트
const targets = {};
data.forEach(c => {
  const allMentions = [
    ...c.data_outsourcing.map(o => o.trustee),
    ...c.third_party_provision.map(t => t.recipient)
  ];
  
  allMentions.forEach(t => {
    // 타겟 이름 정제
    const cleanT = t.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim();
    
    if (!collectedSet.has(cleanT)) {
      targets[t] = (targets[t] || 0) + 1;
    }
  });
});

// 3. 2회 이상 언급된 미수집 타겟 필터링 및 정렬
const missingList = Object.keys(targets)
  .filter(t => targets[t] >= 2)
  .map(name => ({ name, count: targets[name] }))
  .sort((a, b) => b.count - a.count);

// 4. 터미널 출력용 문자열 생성
let output = `총 2회 이상 언급된 미수집 타겟: ${missingList.length}개\n\n`;

// 5번 이상 언급 (주요 타겟)
const topTier = missingList.filter(t => t.count >= 5);
output += `=== 5회 이상 언급된 비교적 주요 타겟 (${topTier.length}개) ===\n`;
topTier.forEach(t => output += `${t.name} (${t.count}회)\n`);

// 3~4회 언급
const midTier = missingList.filter(t => t.count === 3 || t.count === 4);
output += `\n=== 3~4회 언급된 타겟 (${midTier.length}개) ===\n`;
midTier.forEach(t => output += `${t.name} (${t.count}회)\n`);

console.log(output);

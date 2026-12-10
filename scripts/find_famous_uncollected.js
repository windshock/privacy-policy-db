const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const data = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

const collectedSet = new Set(
  data.map(p => p.company_name.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim())
);

const targets = {};
data.forEach(c => {
  const allMentions = [
    ...c.data_outsourcing.map(o => o.trustee),
    ...c.third_party_provision.map(t => t.recipient)
  ];
  
  allMentions.forEach(t => {
    const cleanT = t.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim();
    if (!collectedSet.has(cleanT)) {
      targets[t] = (targets[t] || 0) + 1;
    }
  });
});

const famousKeywords = ['삼성', '현대', 'SK', 'LG', '구글', 'Google', '애플', 'Apple', '메타', 'Meta', '페이스북', 'Facebook', '아마존', 'Amazon', 'IBM', '오라클', 'Oracle', '카카오', '네이버', '쿠팡', '우아한형제들', '배달의민족', '토스', '비바리퍼블리카', '당근', '롯데', '신세계', '이마트', 'CJ', 'GS', 'KT', 'KISA', '한국인터넷진흥원', '우체국', '국세청', '경찰청', '마이크로소프트', 'Microsoft', 'NICE', '나이스', 'KCB'];

const famousUncollected = Object.keys(targets).filter(t => {
  const clean = t.replace(/\s/g, '').toLowerCase();
  return famousKeywords.some(k => clean.includes(k.toLowerCase()));
}).map(t => ({ name: t, count: targets[t] })).sort((a, b) => b.count - a.count);

console.log(`=== 미수집된 타겟 중 네임드(키워드 매칭) 기업 목록 (${famousUncollected.length}개) ===`);
famousUncollected.forEach(t => console.log(`${t.name} (${t.count}회)`));

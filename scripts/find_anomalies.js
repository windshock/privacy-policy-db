const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const data = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

let maxOutsourcing = { count: 0, company: null };
let maxThirdParty = { count: 0, company: null };
let zeroConnections = [];

for (const p of data) {
  const outCount = p.data_outsourcing.length;
  const tpCount = p.third_party_provision.length;
  
  if (outCount > maxOutsourcing.count) {
    maxOutsourcing = { count: outCount, company: p.company_name };
  }
  
  if (tpCount > maxThirdParty.count) {
    maxThirdParty = { count: tpCount, company: p.company_name };
  }
  
  if (outCount === 0 && tpCount === 0) {
    zeroConnections.push(p.company_name);
  }
}

console.log('=== 이상치(Anomaly) 리포트 ===');
console.log(`1. 가장 위탁업체가 많은 회사 (Over-sharer): ${maxOutsourcing.company} (${maxOutsourcing.count}곳)`);
console.log(`2. 가장 제3자 제공이 많은 회사: ${maxThirdParty.company} (${maxThirdParty.count}곳)`);
console.log(`3. 위탁/제공 내역이 아예 0개인 '단절된(Ghost)' 회사 수: ${zeroConnections.length}곳`);

// 상위 과다 위탁 회사 Top 5
const topOutsourcers = [...data].sort((a,b) => b.data_outsourcing.length - a.data_outsourcing.length).slice(0, 5);
console.log('\n[위탁업체 수 Top 5]');
topOutsourcers.forEach(p => console.log(`- ${p.company_name}: ${p.data_outsourcing.length}개`));

// 상위 과다 제3자 제공 Top 5
const topThirdParties = [...data].sort((a,b) => b.third_party_provision.length - a.third_party_provision.length).slice(0, 5);
console.log('\n[제3자 제공 수 Top 5]');
topThirdParties.forEach(p => console.log(`- ${p.company_name}: ${p.third_party_provision.length}개`));


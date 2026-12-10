const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const outputPath = path.join(__dirname, '../docs/flow-map/unique_extracted_companies.txt');

const data = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

const uniqueNames = new Set();
for (const company of data) {
  company.data_outsourcing.forEach(o => uniqueNames.add(o.trustee));
  company.third_party_provision.forEach(t => uniqueNames.add(t.recipient));
}

const sortedNames = Array.from(uniqueNames).sort();
fs.writeFileSync(outputPath, sortedNames.join('\n'), 'utf8');

console.log(`총 ${sortedNames.length}개의 고유 수탁사/제3자 기업명이 추출되어 저장되었습니다.`);

const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));

let missingStrictKeywords = [];

for (const file of files) {
  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');
  if (!text.includes('보호책임') && !text.includes('보호담당')) {
    missingStrictKeywords.push(file);
  }
}

console.log(`총 ${files.length}개의 파일 중 '보호책임' 또는 '보호담당' 키워드가 없는 파일 수: ${missingStrictKeywords.length}개`);
if (missingStrictKeywords.length > 0) {
  console.log('목록 샘플:', missingStrictKeywords.slice(0, 20));
}

const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));

let missingStrictKeywords = [];

for (const file of files) {
  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');
  // 정확히 '자'가 붙은 '보호책임자' 또는 '보호담당자' 검사
  if (!text.includes('보호책임자') && !text.includes('보호담당자')) {
    missingStrictKeywords.push(file);
  }
}

console.log(`총 ${files.length}개의 파일 중 '보호책임자' 또는 '보호담당자' 키워드가 없는 파일 수: ${missingStrictKeywords.length}개`);
if (missingStrictKeywords.length > 0) {
  console.log('목록 샘플:', missingStrictKeywords.slice(0, 20));
}

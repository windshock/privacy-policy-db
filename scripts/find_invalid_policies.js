const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));

let invalidFiles = [];

for (const file of files) {
  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');
  if (!text.includes('개인정보') || (!text.includes('책임자') && !text.includes('담당자'))) {
    invalidFiles.push(file);
  }
}

console.log(`총 ${files.length}개의 방침 중 '개인정보' 또는 '책임자/담당자' 키워드가 없는 가짜(Noise) 파일 수: ${invalidFiles.length}개`);
console.log(invalidFiles.slice(0, 15));

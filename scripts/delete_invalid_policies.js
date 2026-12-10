const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));

let deletedCount = 0;

for (const file of files) {
  const filePath = path.join(policiesDir, file);
  const text = fs.readFileSync(filePath, 'utf8');
  // 엄격한 검증 룰: "보호책임" 또는 "보호담당"이 반드시 있어야 함.
  if (!text.includes('보호책임') && !text.includes('보호담당')) {
    fs.unlinkSync(filePath);
    deletedCount++;
  }
}

console.log(`엄격한 검증 적용: 총 ${deletedCount}개의 가짜 방침 파일이 추가로 삭제되었습니다.`);

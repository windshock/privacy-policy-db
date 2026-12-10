const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));

let mismatchCount = 0;
let mismatchSamples = [];
let placeholderCount = 0;
let placeholderSamples = [];

for (const file of files) {
  const companyName = file.replace('.txt', '');
  // 정규표현식으로 (주), 주식회사, 유한회사 등 제거하고 핵심 이름만 추출
  let coreName = companyName.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim();
  
  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');
  // 첫 500글자 (대략 첫 문단) 추출
  const firstParagraph = text.slice(0, 500);

  // 1. 핵심 이름이 첫 문단에 없는 경우 (불일치)
  if (!firstParagraph.includes(coreName)) {
    mismatchCount++;
    mismatchSamples.push({ file: companyName, coreName, snippet: firstParagraph.slice(0, 100).replace(/\n/g, ' ') });
  }

  // 2. 템플릿의 [회사명], (주)회사명, OOO 등 플레이스홀더를 그대로 방치한 경우
  if (firstParagraph.includes('[회사명]') || firstParagraph.includes('<회사명>') || firstParagraph.includes('OOO')) {
    placeholderCount++;
    placeholderSamples.push(companyName);
  }
}

console.log(`총 ${files.length}개 파일 검사 완료`);
console.log(`--------------------------------------------------`);
console.log(`[불일치 경고] 파일명(대상 기업)과 첫 문단의 회사명이 다른 파일: ${mismatchCount}개`);
if (mismatchCount > 0) {
  console.log('불일치 샘플 (최대 10개):');
  mismatchSamples.slice(0, 10).forEach(s => {
    console.log(`- 파일명: ${s.file} (검색어: ${s.coreName})`);
    console.log(`  첫 문단 일부: "${s.snippet}..."`);
  });
}

console.log(`\n[복붙 경고] 템플릿 [회사명]이나 OOO 등을 안 지우고 그대로 방치한 파일: ${placeholderCount}개`);
if (placeholderCount > 0) {
  console.log('게으른 복붙 기업 샘플:', placeholderSamples.slice(0, 10));
}

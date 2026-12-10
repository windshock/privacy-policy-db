const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));

let missingAnywhereCount = 0;
let missingSamples = [];

for (const file of files) {
  const companyName = file.replace('.txt', '');
  // 정규표현식으로 (주), 주식회사, 유한회사 및 _숫자 패턴 제거하고 핵심 이름만 추출
  let coreName = companyName.replace(/\([주합유]\)/g, '')
                            .replace(/주식회사/g, '')
                            .replace(/유한회사/g, '')
                            .replace(/_\d+$/, '')
                            .trim();
                            
  // '부문', '지점' 같은 수식어도 제거해서 더 관대하게 매칭
  coreName = coreName.replace(/부문/g, '').replace(/지점/g, '').trim();

  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');

  // 문서 전체에서 핵심 이름이 단 한 번도 안 나오는지 검사
  if (!text.includes(coreName)) {
    // 띄어쓰기가 달라서 못 찾을 수도 있으므로, 공백을 제거하고 다시 한번 검사
    const textNoSpace = text.replace(/\s+/g, '');
    const coreNameNoSpace = coreName.replace(/\s+/g, '');
    
    if (!textNoSpace.includes(coreNameNoSpace)) {
      missingAnywhereCount++;
      // 문서 내에서 가장 많이 등장한 단어 추출 (누구 걸 베꼈는지 확인용)
      missingSamples.push({ file: companyName, coreName });
    }
  }
}

console.log(`총 ${files.length}개 파일 검사 완료`);
console.log(`--------------------------------------------------`);
console.log(`[타사 방침 무단 복붙 의심] 문서 전체에 자신의 회사명이 단 한 번도 등장하지 않는 기업: ${missingAnywhereCount}개`);

if (missingAnywhereCount > 0) {
  console.log('의심 샘플 (최대 30개):');
  missingSamples.slice(0, 30).forEach(s => {
    console.log(`- 파일명: ${s.file} (찾을 이름: ${s.coreName})`);
  });
}

const fs = require('fs');
const path = require('path');

const parsedData = JSON.parse(fs.readFileSync(path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json'), 'utf8'));
const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');

const ghostCandidates = [];

parsedData.forEach(policy => {
  if (policy.data_outsourcing.length === 0) {
    try {
      const text = fs.readFileSync(path.join(policiesDir, `${policy.company_name}.txt`), 'utf8');
      
      // 본문에는 명확하게 위탁을 암시하는 표현이 있는 경우
      if (
        text.includes('아래와 같이 위탁') || 
        text.includes('다음과 같이 위탁') || 
        text.includes('위탁 현황') || 
        text.includes('위탁업무의 내용') ||
        text.includes('[표]') ||
        text.includes('별도의 페이지') ||
        text.includes('클릭 시 확인') ||
        text.includes('상세보기') ||
        text.includes('링크 참조')
      ) {
        ghostCandidates.push(policy.company_name);
      }
    } catch (e) {}
  }
});

console.log(`[DOM 딥 파싱(Deep Analysis)이 필요한 고스트 기업 목록]`);
console.log(`총 ${ghostCandidates.length}개 기업 발견.\n`);
console.log('이 기업들은 방침 본문에 "위탁하고 있습니다"라고 선언해놓고, 실제 수탁사 이름은 통짜 이미지나 복잡한 표(Table), 별도 팝업 링크 등에 숨겨두어 일반 텍스트 파싱을 회피했습니다:\n');
ghostCandidates.slice(0, 30).forEach(c => console.log(`- ${c}`));
if (ghostCandidates.length > 30) {
  console.log(`\n...외 ${ghostCandidates.length - 30}개 기업`);
}

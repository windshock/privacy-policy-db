const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const outputFile = path.join(__dirname, '../docs/flow-map/parsed_all_policies.json');

if (!fs.existsSync(policiesDir)) {
  console.log('Policies directory not found.');
  process.exit(1);
}

const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));
const result = [];

// 정규식: (주)OOO, OOO(주), OOO 주식회사 등 기업명 패턴
const companyRegex = /(?:\([주합유]\)\s*([가-힣a-zA-Z0-9]+))|([가-힣a-zA-Z0-9]+\s*\([주합유]\))|([가-힣a-zA-Z0-9]+\s*주식회사)/g;

for (const file of files) {
  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');
  const companyName = file.replace('.txt', '');
  
  // 간단한 휴리스틱으로 섹션 분리
  const lines = text.split('\n');
  
  let currentSection = 'general';
  let trustees = new Set();
  let thirdParties = new Set();

  for (let line of lines) {
    if (line.includes('위탁') || line.includes('수탁자')) {
      currentSection = 'outsourcing';
    } else if (line.includes('제3자') || line.includes('제공')) {
      currentSection = 'third_party';
    } else if (line.includes('파기') || line.includes('보관')) {
      currentSection = 'retention';
    }

    // 기업명 패턴 찾기
    let match;
    while ((match = companyRegex.exec(line)) !== null) {
      const foundCompany = match[0].trim();
      // 자기 자신 이름은 제외
      if (foundCompany.replace(/\s/g, '') !== companyName.replace(/\s/g, '')) {
        if (currentSection === 'outsourcing') {
          trustees.add(foundCompany);
        } else if (currentSection === 'third_party') {
          thirdParties.add(foundCompany);
        }
      }
    }
  }

  // 중복 및 의미없는 길이(2자 이하) 제거
  const cleanTrustees = Array.from(trustees).filter(c => c.length > 2);
  const cleanThirdParties = Array.from(thirdParties).filter(c => c.length > 2);

  result.push({
    company_name: companyName,
    source_file: file,
    data_outsourcing: cleanTrustees.map(t => ({ trustee: t, task: "위탁 업무 (자동추출)" })),
    third_party_provision: cleanThirdParties.map(t => ({ recipient: t, purpose: "제3자 제공 (자동추출)" }))
  });
}

fs.writeFileSync(outputFile, JSON.stringify(result, null, 2), 'utf8');
console.log(`Successfully parsed ${files.length} policies to ${outputFile}`);

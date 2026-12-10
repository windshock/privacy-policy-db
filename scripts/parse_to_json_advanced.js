const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const outputFile = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v2.json');

if (!fs.existsSync(policiesDir)) {
  console.log('Policies directory not found.');
  process.exit(1);
}

const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));
const result = [];

// 정규식 고도화: (주)OOO, OOO(주), 주식회사 OOO, 유한회사 OOO
const companyRegex = /(?:\([주합유]\)\s*([가-힣a-zA-Z0-9]+))|([가-힣a-zA-Z0-9]+\s*\([주합유]\))|(?:주식회사|유한회사)\s*([가-힣a-zA-Z0-9]+)/g;

// 주요 생태계 기업 사전 (포맷 없이도 잡아낼 놈들)
const ecosystemDict = [
  'KG이니시스', '토스페이먼츠', 'NHN한국사이버결제', 'NHN KCP', '나이스페이먼츠', '나이스페이', 'KICC', '한국정보통신', '다날', '모빌리언스', '갤럭시아머니트리', '페이레터', '카카오페이', '네이버페이',
  'CJ대한통운', '한진택배', '롯데택배', '로젠택배', '우체국', '우체국택배', '일양로지스', '경동택배',
  '아마존웹서비시즈', 'AWS', '메가존클라우드', '메가존', '베스핀글로벌', '구글클라우드', 'GCP', '마이크로소프트', 'Azure', '가비아', '카페24', '후이즈', 'NHN클라우드', '네이버클라우드',
  '카카오', '네이버', '나이스평가정보', 'NICE평가정보', '코리아크레딧뷰로', 'KCB', 'SCI평가정보', '한국모바일인증', '다우기술', '비즈톡', '슈어엠', '루나소프트'
];

// 자신을 지칭하는 문자열 정제 (예: "(주) 롯데쇼핑_2" -> "롯데쇼핑")
function getBaseCompanyName(filename) {
  let name = filename.replace('.txt', '');
  name = name.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '');
  name = name.replace(/_\d+$/, ''); // _1, _2 제거
  return name.trim();
}

for (const file of files) {
  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');
  const baseName = getBaseCompanyName(file);
  const lines = text.split('\n');
  
  let currentSection = 'general';
  let trustees = new Set();
  let thirdParties = new Set();

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    
    // 섹션 감지 (주변 2줄 포함해서 약간의 문맥 고려)
    if (line.includes('위탁') || line.includes('수탁자') || line.includes('수탁업체')) {
      currentSection = 'outsourcing';
    } else if (line.includes('제3자') || line.includes('제공받는') || line.includes('제공처')) {
      currentSection = 'third_party';
    } else if (line.includes('파기') || line.includes('보관기간')) {
      currentSection = 'retention';
    }

    // 해당 섹션일 때만 추출 진행
    if (currentSection === 'outsourcing' || currentSection === 'third_party') {
      
      // 1. 정규식 매칭
      let match;
      while ((match = companyRegex.exec(line)) !== null) {
        // match[1], match[2], match[3] 중 캡처된 것
        const foundCompany = match[0].trim();
        const cleanFound = foundCompany.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').trim();
        
        // 자사 필터링 및 2자 이하 제외
        if (cleanFound.length > 1 && !cleanFound.includes(baseName) && !baseName.includes(cleanFound)) {
          if (currentSection === 'outsourcing') trustees.add(foundCompany);
          else thirdParties.add(foundCompany);
        }
      }

      // 2. 생태계 사전(Dictionary) 매칭
      for (const eco of ecosystemDict) {
        if (line.includes(eco)) {
          // 이미 추가된 회사인지 확인 (예: '나이스페이먼츠(주)'가 이미 추가되었으면 '나이스페이먼츠'는 스킵)
          let alreadyHas = false;
          const targetSet = currentSection === 'outsourcing' ? trustees : thirdParties;
          for (const existing of targetSet) {
            if (existing.includes(eco)) alreadyHas = true;
          }
          
          if (!alreadyHas && !eco.includes(baseName) && !baseName.includes(eco)) {
            targetSet.add(eco);
          }
        }
      }
    }
  }

  // 중복 및 의미없는 길이(1자 이하) 제거, 기타 노이즈 필터
  const noiseWords = ['개인정보', '이용목적', '위탁업무', '보유기간', '홈페이지', '해당사항', '없음'];
  const filterNoise = (arr) => arr.filter(c => c.length > 1 && !noiseWords.some(n => c.includes(n)));

  result.push({
    company_name: file.replace('.txt', ''),
    source_file: file,
    data_outsourcing: filterNoise(Array.from(trustees)).map(t => ({ trustee: t, task: "위탁 업무 (자동추출)" })),
    third_party_provision: filterNoise(Array.from(thirdParties)).map(t => ({ recipient: t, purpose: "제3자 제공 (자동추출)" }))
  });
}

fs.writeFileSync(outputFile, JSON.stringify(result, null, 2), 'utf8');
console.log(`Successfully parsed ${files.length} policies to ${outputFile}`);

const fs = require('fs');
const path = require('path');
// 회사명 정규화는 공유 모듈을 단일 소스로 사용 (별칭 사전 통합)
const { deepCleanCompanyName } = require('./lib/companyName');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const outputFile = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');

if (!fs.existsSync(policiesDir)) {
  console.log('Policies directory not found.');
  process.exit(1);
}

const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));
const result = [];

const companyRegex = /(?:\([주합유]\)\s*([가-힣a-zA-Z0-9]+))|([가-힣a-zA-Z0-9]+\s*\([주합유]\))|(?:주식회사|유한회사)\s*([가-힣a-zA-Z0-9]+)|([가-힣a-zA-Z0-9]+)\s*(?:주식회사|유한회사)|(?:㈜)\s*([가-힣a-zA-Z0-9]+)|([가-힣a-zA-Z0-9]+)\s*(?:㈜)/g;

const ecosystemDict = [
  'KG이니시스', '토스페이먼츠', 'NHN한국사이버결제', 'NHN KCP', '나이스페이먼츠', '나이스페이', 'KICC', '한국정보통신', '다날', '모빌리언스', '갤럭시아머니트리', '페이레터', '카카오페이', '네이버페이',
  'CJ대한통운', '한진택배', '롯데택배', '로젠택배', '우체국', '일양로지스', '경동택배',
  '아마존웹서비시즈', 'AWS', '메가존클라우드', '메가존', '베스핀글로벌', '구글클라우드', 'GCP', '마이크로소프트', 'Azure', '가비아', '카페24', '후이즈', 'NHN클라우드', '네이버클라우드',
  '카카오', '네이버', '나이스평가정보', 'NICE평가정보', '코리아크레딧뷰로', 'KCB', 'SCI평가정보', '한국모바일인증', '다우기술', '비즈톡', '슈어엠', '루나소프트',
  '포스코DX', '에스원', 'SK쉴더스', 'ADT캡스', '엠피온'
];

// 정제 함수(deepCleanCompanyName)는 ./lib/companyName 공유 모듈에서 가져온다.

const ecosystemSetFlat = new Set([...ecosystemDict, 'NICE평가정보', '코리아크레딧뷰로', 'KT', 'LG유플러스', '카카오페이', 'KG이니시스', 'NHN KCP', '토스페이먼츠', '신세계I&C', '메가존클라우드', '효성FMS', 'KT알파', 'SK플래닛', '고려신용정보', '인포뱅크', '쿠콘', '한국정보인증', '나이스정보통신', 'KIS정보통신', '드림시큐리티', '현대카드', '삼성카드', '휴머스온', '신한카드', '하나카드', '롯데카드', 'KB국민카드', '카카오뱅크', '네이버페이', '트랜스코스모스코리아', '기웅정보통신', '블룸에이아이', 'KSNET', '채널톡', 'CJ올리브네트웍스']);

function getBaseCompanyName(filename) {
  let name = filename.replace('.txt', '');
  name = name.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '');
  name = name.replace(/_\d+$/, '');
  return deepCleanCompanyName(name);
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
    
    if (line.includes('위탁') || line.includes('수탁자') || line.includes('수탁업체')) {
      currentSection = 'outsourcing';
    } else if (line.includes('제3자') || line.includes('제공받는') || line.includes('제공처')) {
      currentSection = 'third_party';
    } else if (line.includes('파기') || line.includes('보관기간')) {
      currentSection = 'retention';
    }

    if (currentSection === 'outsourcing' || currentSection === 'third_party') {
      // 1. Bullet point/Colon list matching heuristic (e.g. 수탁자 : 포스코DX, 수탁업체명 : 스티비)
      const listMatch = line.match(/(?:수탁자|수탁업체|수탁사|위탁처|제공처)\s*(?:명)?\s*:\s*([가-힣a-zA-Z0-9\s()㈜]+)/);
      if (listMatch) {
        let foundCompany = listMatch[1].trim();
        let cleanFound = deepCleanCompanyName(foundCompany);
        if (cleanFound.length > 1 && !cleanFound.includes(baseName) && !baseName.includes(cleanFound)) {
          const finalName = ecosystemSetFlat.has(cleanFound) ? cleanFound : `(주)${cleanFound}`;
          if (finalName) {
            if (currentSection === 'outsourcing') trustees.add(finalName);
            else thirdParties.add(finalName);
          }
        }
      }

      let match;
      while ((match = companyRegex.exec(line)) !== null) {
        let foundCompany = match[0].trim();
        let cleanFound = deepCleanCompanyName(foundCompany);
        
        if (cleanFound.length > 1 && !cleanFound.includes(baseName) && !baseName.includes(cleanFound)) {
          // 알려진 생태계 기업은 (주)를 붙이지 않음
          const finalName = ecosystemSetFlat.has(cleanFound) ? cleanFound : `(주)${cleanFound}`;
          if (finalName) {
            if (currentSection === 'outsourcing') trustees.add(finalName);
            else thirdParties.add(finalName);
          }
        }
      }

      for (const eco of ecosystemDict) {
        if (line.includes(eco)) {
          let alreadyHas = false;
          const cleanEco = deepCleanCompanyName(eco);
          const targetSet = currentSection === 'outsourcing' ? trustees : thirdParties;
          for (const existing of targetSet) {
            if (existing.includes(cleanEco) || cleanEco.includes(existing)) alreadyHas = true;
          }
          
          if (!alreadyHas && !cleanEco.includes(baseName) && !baseName.includes(cleanEco)) {
            targetSet.add(cleanEco);
          }
        }
      }
    }
  }

  // 최종 노이즈 필터링 (주석 기호 '(주)'로 인해 잘못 추출된 일반 명사들 대거 숙청)
  const noiseWords = [
    '개인정보', '정보주체', '결제', '법령', '고객', '정보', '경우', '목적',
    '운영', '업무', '홈페이지', '대표', '성명', '안심번호', '사항', '내용', 
    '제공', '동의', '수탁', '위탁', '처리', '이용', '수집', '관리', '유지보수', 
    '시스템', '서비스', '안내', '발송', '본인', '인증', '확인', '배송', '택배', 
    '구매', '환불', '취소', '상담', '민원', '불만', '이벤트', '마케팅', '광고', 
    '홍보', '프로모션', '경품', '당첨', '지급', '보관', '파기', '절차', '방법', 
    '기한', '보존', '기간', '항목', '근거', '수탁자', '업체', '위탁받는', '제공받는', 
    '이하', '해당', '관련', '기타', '웹사이트', '모바일', '어플리케이션', '앱',
    '이름', '주소', '연락처', '전화번호', '이메일', '생년월일', '성별', '내국인',
    '동의', '거부', '불이익', '위탁업무', '제공목적', '제공항목', '제공기간',
    '플러스', '코리아', '플라', '디아', '오픈', '국민', '신세계', '네트웍스', '아이앤씨', '솔루션'
  ];
  
  const filterNoise = (arr) => arr.filter(c => {
    if (c.length <= 2 && !ecosystemSetFlat.has(c)) return false;
    for (const noise of noiseWords) {
      if (c.includes(noise)) return false;
    }
    return true;
  });

  result.push({
    company_name: file.replace('.txt', ''),
    source_file: file,
    data_outsourcing: filterNoise(Array.from(trustees)).map(t => ({ trustee: t, task: "위탁 업무 (자동추출)" })),
    third_party_provision: filterNoise(Array.from(thirdParties)).map(t => ({ recipient: t, purpose: "제3자 제공 (자동추출)" }))
  });
}

fs.writeFileSync(outputFile, JSON.stringify(result, null, 2), 'utf8');
console.log(`Successfully parsed ${files.length} policies to ${outputFile}`);

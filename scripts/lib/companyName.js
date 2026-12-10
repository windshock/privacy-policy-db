// 회사명 정규화 공유 모듈 (single source of truth)
//
// 기존에 analyze_depth_weighted_risk.js(별칭 34개)와 parse_to_json_v3.js(별칭 66개)에
// 각각 별도의 정규화 로직/별칭 사전이 있어 동일 회사가 그래프에서 분리되는 문제가 있었다.
// 두 사전을 합집합으로 병합하고 정규화 로직을 한 곳으로 통일한다.
//
// - aliases: 정규화 키(공백·법인격 제거 형태) -> 표준 표기
// - canonicalName(value): 그래프 노드 키 생성용. 파일명 접미사(_N, .txt)·법인격·공백 제거 후 별칭 매핑
// - deepCleanCompanyName(name): 표 파싱용. canonicalName + 헤더 오염어/조사/앞자리 숫자 제거

const aliases = {
  // --- 결제/PG ---
  '케이지이니시스': 'KG이니시스',
  '엔에이치엔케이씨피': 'NHN KCP',
  'NHN한국사이버결제': 'NHN KCP',
  'NHNKCP': 'NHN KCP', // 공백 제거 정규화 후에도 표준 표기로 수렴시킴
  'NHNKCP한국사이버결제': 'NHN KCP',
  '나이스페이': '나이스페이먼츠',
  '나이스페': '나이스페이먼츠',
  '나이스페이먼츠': '나이스페이먼츠',
  'NICE페이먼츠': '나이스페이먼츠',
  '토스': '토스페이먼츠',
  '토스페': '토스페이먼츠',
  '비바리퍼블리카': '토스페이먼츠',
  '카카오페': '카카오페이',
  '에스에스지페이먼츠': 'SSG페이',
  '핵토파이낸셜': '헥토파이낸셜',
  '모빌리언스': 'KG모빌리언스',
  '케이지모빌리언스': 'KG모빌리언스',
  'KG모빌리언스': 'KG모빌리언스',
  '엔에치앤페이코': 'NHN페이코',
  '엔에이치엔페이코': 'NHN페이코',
  // --- 신용평가/CB ---
  '코리아크레딧뷰로': 'KCB',
  '코리아크레딧뷰': 'KCB',
  '나이스평가정보': 'NICE평가정보',
  'NICE신용평가정보': 'NICE평가정보',
  // --- 클라우드/IT ---
  '아마존웹서비시즈': 'AWS',
  '아마존웹서비스': 'AWS',
  '아마존웹서비시스': 'AWS',
  '아마존': 'AWS',
  '메가존': '메가존클라우드',
  '한국마이크로소프트': '마이크로소프트',
  'LGCNS': 'LG CNS',
  '엘지씨엔에스': 'LG CNS',
  '삼성에스디에스': '삼성SDS',
  '에스케이플래닛': 'SK플래닛',
  '엔에이치엔클라우드': 'NHN클라우드',
  '지에스네오텍': 'GS네오텍',
  '효성아이티엑스': '효성ITX',
  '삼정데이타': '삼정데이터',
  '씨엔아이테크': '씨앤아이테크',
  '씨제이올리브네트웍스': 'CJ올리브네트웍스',
  // --- 통신 ---
  '케이티': 'KT',
  '에스케이텔레콤': 'SK텔레콤',
  '에스케이엠앤': 'SK엠앤',
  '엘지유플러스': 'LG유플러스',
  '엘지헬로비전': 'LG헬로비전',
  '케이티알파': 'KT알파',
  '케이티씨에스': 'ktcs',
  '피씨엔': 'PCN',
  '콜케이트': '콜게이트',
  // --- 카드/금융 ---
  '국민카드': 'KB국민카드',
  '케이비국민카드': 'KB국민카드',
  '비씨카드': 'BC카드',
  // --- 메시징/기타 ---
  '케이에스넷': 'KSNET',
  '채널코퍼레이션': '채널톡',
  '에이디티캡스': 'ADT캡스',
  '효성에프엠에스': '효성FMS',
  '쿠콘CMS출금동의ARS녹취': '쿠콘',
  '쿠콘(구.케이아이비넷)': '쿠콘',
  '쿠콘구케이아이비넷': '쿠콘',
  '씨엠비': 'CMB',
  '신세계아이앤씨': '신세계I&C',
  '아이피시': '아이피씨',
  // --- 유통/소비재 ---
  '지에스리테일': 'GS리테일',
  '비지에프로지스': 'BGF로지스',
  '비지에프푸드': 'BGF푸드',
  '비지에프휴먼넷': 'BGF휴먼넷',
  '엘지생활건강': 'LG생활건강',
  '에스케이매직': 'SK매직',
  '코웨': '코웨이',
  '동진에프앤비': '동진에프엔비',
  '마이프랜드': '마이프랜즈',
  '블룸에이아': '블룸에이아이',
  '비어케': '비어케이',
  '에이치엔비': '에이치앤비',
  '풀리큐브': '폴리큐브', // OCR/오타로 갈라진 동일 회사
  '엘지전자': 'LG전자',
  '비지에프리테일': 'BGF리테일',
};

// 회사명이 아닌 추출 쓰레기 토큰(표 본문/접속어 오인식). 정규화 후 이 집합과 정확히 일치하면 무효 처리.
const DENYLIST = new Set([
  '따라', '위반하여', '수탁사', '수탁자', '위탁', '제공', '목적', '처리',
  '항목', '기간', '동일', '파기', '총칙', '업체로서', '서비스', '서비스는',
  'SK', '번가', '비디', // 잘린 회사명 토막(추출 노이즈)
  'Service', 'service', // 표 본문 영어 단어 오인식
]);

// 그래프 노드 키 생성용: 파일명/법인격/공백 제거 후 별칭 매핑. 쓰레기 토큰은 ''(무효) 반환.
function canonicalName(value) {
  const name = String(value || '')
    .replace(/\.txt$/, '')
    .replace(/_.+$/, '') // 파일/서비스 구분용 접미사 제거: _1, _2, _OK캐쉬백, _오락 등
    .replace(/\([주합유]\)/g, '')
    .replace(/[㈜㈔]/g, '')
    .replace(/주식회사/g, '')
    .replace(/유한회사/g, '')
    .replace(/\s+/g, '')
    .trim();
  if (!name || DENYLIST.has(name)) return '';
  return aliases[name] || name;
}

// 표 파싱용: canonicalName 전처리 + 헤더 오염어/조사/앞자리 숫자 제거
const STOP_WORDS = ['총칙', '파기', '동일', '업체로서', '서비스는', '서비스', '목적', '위탁', '제공', '수탁자', '처리', '항목', '기간'];

function deepCleanCompanyName(name) {
  let clean = String(name || '')
    .replace(/\([주합유]\)/g, '')
    .replace(/주식회사/g, '')
    .replace(/유한회사/g, '')
    .replace(/\(\)/g, '')
    .trim();

  for (const word of STOP_WORDS) {
    if (clean.startsWith(word)) clean = clean.substring(word.length);
    if (clean.endsWith(word)) clean = clean.substring(0, clean.length - word.length);
  }

  clean = clean.replace(/[은는이가을를과와에로의]+$/, '');
  clean = clean.replace(/^[0-9]+/, '');
  clean = clean.trim();

  return aliases[clean] || clean;
}

// 파일명 등 사람이 읽는 표시용(법인격은 유지, 접미사만 제거)
function displaySourceName(value) {
  return String(value || '')
    .replace(/\.txt$/, '')
    .replace(/_\d+$/, '')
    .trim();
}

module.exports = { aliases, canonicalName, deepCleanCompanyName, displaySourceName };

// 회사명 정규화 공유 모듈 (single source of truth)
//
// 기존에 analyze_depth_weighted_risk.js(별칭 34개)와 parse_to_json_v3.js(별칭 66개)에
// 각각 별도의 정규화 로직/별칭 사전이 있어 동일 회사가 그래프에서 분리되는 문제가 있었다.
// 두 사전을 합집합으로 병합하고 정규화 로직을 한 곳으로 통일한다.
//
// - aliases: 정규화 키(공백·법인격 제거 형태) -> 표준 표기
// - canonicalName(value): 그래프 노드 키 생성용. 파일명 접미사(_N, .txt)·법인격·공백 제거 후 별칭 매핑
// - deepCleanCompanyName(name): 표 파싱용. canonicalName + 헤더 오염어/조사/앞자리 숫자 제거

// 별칭·무효 토큰 사전은 company_aliases.json에 있다(Python ppdb.names와 공유).
const { aliases, denylist } = require('./company_aliases.json');

// 회사명이 아닌 추출 쓰레기 토큰(표 본문/접속어 오인식). 정규화 후 이 집합과 정확히 일치하면 무효 처리.
const DENYLIST = new Set(denylist);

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

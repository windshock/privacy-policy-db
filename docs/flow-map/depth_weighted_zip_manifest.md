# ZIP Manifest: Depth-Weighted 재수탁 생태계 시각화 패키지

이 ZIP은 다른 LLM 또는 이미지 생성 도구가 프로젝트 맥락과 분석 결과를 함께 파악하도록 구성한 전달용 패키지다.

## 먼저 읽을 파일

1. `docs/flow-map/depth_weighted_visual_brief.md`
   - 이미지 생성용 핵심 브리프, 메시지, 수치, 프롬프트 예시.
2. `docs/flow-map/depth_weighted_risk_report.md`
   - depth-weighted 위험도 분석 결과.
3. `docs/flow-map/n_tier_ecosystem_final_report.md`
   - N차 재수탁 생태계 매핑 프로젝트의 기존 요약.
4. `README.md` 및 `AGENTS.md`
   - DetonGap 프로젝트 전체 맥락.

## 분석 산출물

- `docs/flow-map/depth_weighted_risk.json`
  - 전체 depth-weighted 분석 결과 JSON.
- `docs/flow-map/parsed_all_policies_v3.json`
  - 개인정보처리방침에서 자동 추출한 원청별 수탁/제3자 제공 관계.
- `docs/flow-map/all_aliases.txt`
  - 수탁사/제3자 빈도 목록.
- `docs/flow-map/network_map_sector.html`
  - 섹터 네트워크 HTML 시각화. `직접 위탁만(>=10, 22허브)`과 `재수탁 포함(직접>=10 또는 전체도달>=50, hidden tail 제외, 30허브)` 토글을 제공한다. KG모빌리언스와 한국모바일인증은 재수탁 포함 모드에 포함된다.
- `docs/flow-map/vis-network.min.js`
  - 네트워크 HTML 파일을 로컬에서 열 때 필요한 vis-network 런타임.
- `docs/flow-map/depth_weighted_risk_visualization.html`
  - depth-weighted 분석을 시스템 허브와 hidden tail risk로 나눠 보여주는 정적 HTML 인포그래픽.
- `docs/flow-map/network_map_skplanet.html`
  - SK플래닛 중심 네트워크 맵. SK플래닛으로 들어오는 위탁 원청과 주요 재위탁처를 표시하며, 제3자 제공은 제외.
- `docs/flow-map/depth_weighted_risk_skplanet.html`
  - SK플래닛 중심 depth-weighted 위치 분석. 위탁-only 기준 사분면 내 위치, 점수 분해, hidden tail 제외 이유를 표시.
- `docs/flow-map/hub_candidate_recheck.md`
  - KG모빌리언스 alias split 수정 결과와 쿠콘 누락 가능성 재확인 메모.

## 재현/방법론 파일

- `scripts/analyze_depth_weighted_risk.js`
  - depth-weighted 위험도 산출 스크립트.
- `scripts/build_depth_weighted_visual_html.js`
  - depth-weighted HTML 인포그래픽 생성 스크립트.
- `scripts/build_skplanet_network_html.js`
  - SK플래닛 중심 네트워크 HTML 생성 스크립트.
- `scripts/build_skplanet_depth_visual_html.js`
  - SK플래닛 중심 depth-weighted HTML 생성 스크립트.
- `scripts/build_sector_map_html.js`
  - 섹터 네트워크 맵 생성 스크립트. 직접 모드는 1차 위탁만, 재수탁 포함 모드는 최대 깊이 8의 전체 도달성을 기준으로 산업군별 연결선을 산출한다.
- `scripts/check_hubs.js`
  - 직접 위탁 빈도 기반 허브 점검 스크립트.
- `scripts/parse_to_json_v3.js`
  - 개인정보처리방침 텍스트에서 수탁사/제3자 관계를 추출한 파서.

## 데이터/스키마/한계

- `data/domain-resolution/results.json`
  - 기업별 도메인, 섹터, DNS 포스처 정본.
- `data/domain-resolution/summary.md`
  - 도메인 해석 데이터셋 요약.
- `docs/data-dictionary.md`
  - 주요 JSON 필드 설명.
- `docs/known-limitations.md`
  - 데이터 및 파싱 한계.
- `docs/flow-map/verification_report_v3.md`
  - 수집/정제 검증 보고서.

## 제외한 것

- `.env`, 인증정보, 토큰, 비밀번호류.
- 원본 개인정보처리방침 전문 전체 폴더.
- 실행 바이너리, 서버 키, 실험용 파일.

원본 전문 대신 `parsed_all_policies_v3.json`과 리포트를 포함해, 이미지 생성 및 설명 작성에 필요한 맥락은 유지하면서 전달 크기와 민감도를 줄였다.

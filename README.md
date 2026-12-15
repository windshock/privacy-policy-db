# Privacy Policy DB

기업 개인정보처리방침에서 위탁·재위탁·제3자 제공 관계를 모아 **원문 근거와 시점을 확인할 수 있는 DB**로 관리한다. 기업에서 수탁사로 가는 조회와, 수탁사에서 원청을 찾는 역방향 조회를 함께 제공한다. 공개 근거에 나타난 사업 관계, 개인정보 처리, 시스템 운영, 자산 소유는 서로 다른 주장으로 관리한다. 계획과 진행 상황은 `PLAN.md`에 있다.

## 빠른 시작

Python 3.11 이상의 표준 라이브러리만 쓴다. 단 `collect`와 `discover --render`에는 Playwright(Python)와 Chromium이, PDF 방침 수집에는 `pdftotext`(poppler)가 필요하다. 저장소 루트에서 실행한다.

```sh
python3 -m ppdb build                         # 빈 DB부터 적재 → 검토·탐색 기록 재적용 → 무결성 검사
python3 -m ppdb query SK플래닛                 # 유입·유출 주장 (md, 기본값)
python3 -m ppdb query SK플래닛 --direction incoming --format csv
python3 -m ppdb query SK플래닛 --status verified --format json
python3 -m ppdb show <claim_id>               # 주장 하나의 근거 위치·원문 맥락·검토 이력
python3 -m ppdb review <claim_id> --decision verified --reviewer <이름> --quote '<원문에서 복사한 문자열>'
python3 -m ppdb audit                         # 기준선 실사 보고서 reports/baseline-YYYYMMDD.{md,json}
python3 -m ppdb discover --company SK에너지    # 방침 URL 탐색. 외부 사이트에 요청한다
python3 -m ppdb discover --render --missing-only  # JS로 그리는 푸터 사이트를 렌더링해 다시 탐색
python3 -m ppdb collect --via manual          # 방침 페이지 캡처(Playwright 필요). data/captures/에 번들 생성
python3 -m ppdb query SK플래닛 --direction via # SK플래닛이 다시 맡긴 곳(다른 기업 방침의 재위탁 표)
python3 -m ppdb query 밀알복지재단 --effective-on 2024-01-01  # 그날 시행 중이던 방침 버전 기준(--as-of는 수집일 기준 최신 버전)
python3 -m ppdb case-report skplanet          # 수동 조사 사례별 판정 보고서
python3 -m ppdb pilot select|collect|report   # 시범 수집
python3 -m ppdb diff 밀알복지재단               # 같은 방침의 버전 간 변경 후보(시행일 순)
python3 -m ppdb versions --company 세이브더칠드런  # 수집한 방침 페이지의 '이전 방침' 링크를 찾는다 → collect --via version_link
python3 -m ppdb wayback --company SK플래닛      # Wayback Machine 보관본(연 1회)으로 과거 버전 캡처
python3 -m ppdb attachments --company SK텔레콤   # 본문이 넘긴 위탁·제공 목록 첨부(PDF·현황 페이지) 링크 → collect --via attachment
python3 -m ppdb retable --reason '<사유>'      # 표 추출 JS를 고친 뒤 raw/dom.html에서 tables.json 재생성
python3 -m ppdb stats                         # DB 현황 보고서 reports/db-status-YYYYMMDD.md
python3 -m ppdb appstore --company <회사>      # Google Play 앱 상세의 방침 링크로 방침 URL 찾기(개발자 이름 일치 시)
python3 -m ppdb collect --retry-failed ...   # 실패만 있던 URL 재시도
python3 -m ppdb dedupe-bundles               # 내용이 같은 재수집 번들은 원본을 가리키게 정리
python3 -m ppdb ego-capture                  # 차단(403)으로 실패한 URL을 Ego Lite로 캡처(맥 로컬, 빈 프로필, 캡차는 풀지 않음)
python3 -m ppdb export-legacy                 # DB → 그래프 생성기 입력. 이어서 PPDB_POLICIES_JSON=docs/flow-map/db_export_policies.json PPDB_OUT_SUFFIX=_db node scripts/analyze_depth_weighted_risk.js
# 정밀도 측정 기록: data/eval/, reports/precision-*.md (판정자 AI, 참고 수치)
python3 -m unittest discover tests            # 테스트(합성 픽스처)
```

- DB는 `data/db/policy.sqlite`이며 git에서 제외한다. 언제든 `build`로 다시 만든다.
- 검토(`data/reviews/reviews.jsonl`)와 URL 탐색 결과(`data/discovery/policy_sources.jsonl`)는 다시 만들 수 없는 기록이라 커밋한다. `build`가 DB에 재적용한다.
- 자동 이관된 주장은 모두 `candidate`다. `verified`는 원문 인용과 위치를 첨부한 검토가 있을 때만 붙는다.
- 조회 결과의 빈 값에는 사유가 붙는다. 예: `(파서 자리표시자)`, `(출처 URL 미기록)`, `≤ 2026-06-30…`(수집일 상한).

## 현재 데이터 (2026-12-10)

- 원문 `data/domain-resolution/policies/`: 파일 649개 = `.txt` 647개 + 수집 스크립트 2개. 출처 URL이 있는 원문은 258개다. 수집일은 원본 레포 최초 커밋 시각(2026-06-30)이 상한이다.
- 레거시 입력 `docs/flow-map/parsed_all_policies_v3.json`: 레코드 687개(원문 있음 632, 수동 입력 `ground_truth*` 55), 위탁 후보 3,038건, 제3자 제공 후보 820건. 예전 README의 1,054개는 노이즈 퍼지 전 초기 수집 단계의 수이며, 레코드 단위 대응은 복원할 수 없다.
- DB: 주장 3,838건(위탁 2,882, 재위탁 141, 제3자 제공 815). 자동 근거 위치 결과는 `exact` 2,321, `ambiguous` 1,160, `not_found` 63, 원문 없음 294이다. SK플래닛 유입 주장 10건은 시범 검토를 거쳐 모두 `verified`다.
- 방침 URL 탐색: 924개 조직 중 444곳에서 URL 후보를 확보했다(정적 HTML 기준, `reports/discovery-20261210.md`).
- 새 수집(2026-12-14): 캡처 1,648개(성공 1,536개, 원문 보유 조직 534곳, 주간 재수집·과거 버전·첨부 포함). 추출 주장 약 11.3만 건의 대부분에 업무·목적이 채워져 있다(레거시는 4%). 현황: `reports/db-status-20261214.md`.
- 수집은 DFIRtx 클러스터에서 돈다(`deploy/k8s/README.md`, 주간 CronJob). 원본 증거(WARC·DOM·PDF)는 NAS에 있고 저장소에는 메타·텍스트·표만 있다.
- 추출 정확도(AI 판정, 참고): 정밀도 90.0%(`reports/precision-table-v1-20261214.md`), 재현율 90.7%(`reports/recall-20261214.md`). 사람 확인 목록: `reports/verification-checklist-20261214.md`.
- SK플래닛을 방침에 적은 조직 18곳(역방향 시드·도메인 검색·앱스토어 조회 결과).
- SK플래닛 처리 관계 사례의 버전별 기재 이력과 내부 확인 항목: `reports/skplanet-case-timeline-20261214.md`(`ppdb case-timeline`).
- 한눈에 보기(SK플래닛 사례): `docs/overview/skplanet-overview.html`. 여기서 N차 위탁 네트워크(`skplanet-network.html`)와 관계→서버 탐색기(`skplanet-explorer.html`)로 이어진다. 브라우저로 연다.
- SK플래닛 사례 22행 판정: `db_confirmed` 4, `business_only` 16, `collection_gap` 2(`reports/skplanet-case-verdicts-20261214.md`).
- 자세한 수치와 목록: `reports/baseline-20261210.md`.

조회 결과는 공개 방침에 기재된 **후보**다. 실제 계약이나 현재 운영 여부의 확정값이 아니다. 한계는 `docs/known-limitations.md`, 테이블과 값의 의미는 `docs/data-dictionary.md`에 정리했다.

## 구성

- `ppdb/`: DB 도구(적재, 검사, 조회, 검토, 실사, URL 탐색). 스키마 정본은 `database/migrations/*.sql`이다.
- `scripts/lib/companyName.js`, `scripts/lib/company_aliases.json`: 회사명 정규화. 별칭 사전은 JS와 Python이 함께 쓴다.
- `scripts/`, `docs/flow-map/`: 레거시 수집·파싱·시각화 코드와 산출물(원래 상대경로 유지). 다수가 원본 레포 절대경로에 의존한다. 숫자는 파싱 후보 그래프의 값이다.
- `case-studies/skplanet/`: 공개자료 수동 조사(2026-12-09)와 12개 서비스 후보. 이 자료를 정답 전체로 취급하지 않는다.
- `collectors/snapshot.js`: 새 원문을 SHA-256 주소로 `data/snapshots/`에 보존하는 레거시 도구. `ppdb capture`로 대체할 예정이다.
- 원본: `../intranetDomain` 커밋 `edcc911`에서 분리했다(`docs/migration.md`). DetonGap의 이메일·태그·실행 앱은 원본 레포에 남아 있다.

## 레거시 명령

DB 도입 전의 조회·보고서 명령이다. 파싱 JSON을 직접 읽는다.

```sh
node analysis/reverse-discovery/query.js SK플래닛 --format md
node analysis/reverse-discovery/compare-skplanet.js
node collectors/snapshot.js path/to/policy.txt https://example.org/privacy '회사명' 2026-12-10
node scripts/analyze_depth_weighted_risk.js
node scripts/build_sector_map_html.js
```

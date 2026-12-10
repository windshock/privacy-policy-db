# Privacy Policy DB

기업 개인정보처리방침에서 위탁·재위탁 관계를 추출하고, 기업에서 수탁사로 가는 공급망 분석과 수탁사에서 원청·서비스를 찾는 역방향 조회를 수행한다. 공개 근거에 나타난 사업 관계, 개인정보 처리, 시스템 운영, 자산 소유는 별도 주장으로 관리한다.

## 데이터 출처와 재현

- 원본: `../intranetDomain` (분리 당시 커밋은 `docs/migration.md` 참고).
- `data/domain-resolution/policies/`: 수집된 방침 원문 파일 649개. 파싱 결과의 1,054개 방침 레코드는 파일 수와 다른 단위다. 기존 원문은 수집일·시행일이 일관되게 기록되지 않아 현재 유효성을 보장하지 않는다.
- `docs/flow-map/parsed_all_policies_v3.json`: 기존 파싱 결과의 분리 시점 사본. 파서 재실행 시 기존 보강 결과가 바뀔 수 있으므로 스냅샷을 먼저 만든다.
- `scripts/`: 원래 경로와 상대경로를 유지한 분석/파싱 코드. 수집용 일부 스크립트는 원본 DetonGap의 이메일 데이터에 의존하므로 독립 실행 전 경로 확인이 필요하다.
- `docs/flow-map/`: 보고서·시각화·중간 산출물. 숫자는 파싱 후보 그래프의 값이며 실제 위탁 계약의 확정값이 아니다.
- `case-studies/skplanet/SKP_external_service_inventory_2026-12-09.md`: 공개자료 수동 조사. 이 자료를 정답 전체로 취급하지 않는다.

```sh
node analysis/reverse-discovery/query.js SK플래닛 --format md
node analysis/reverse-discovery/query.js SK플래닛 --format json
node analysis/reverse-discovery/query.js SK플래닛 --format csv
node analysis/reverse-discovery/compare-skplanet.js
node collectors/snapshot.js path/to/policy.txt https://example.org/privacy '회사명' 2026-12-10
node scripts/analyze_depth_weighted_risk.js
node scripts/build_sector_map_html.js
```

역방향 조회의 `incoming`은 해당 기업을 수탁사 또는 제3자 제공처로 기재한 원청, `outgoing`은 해당 기업의 방침에 기재된 상대다. 각 행의 `kind`가 두 관계를 구분한다. 원문 경로가 없는 행이나 업무가 비어 있는 행은 추가 검증 대상으로 남긴다. 현재 파싱 결과에는 원문 근거의 위치·인용과 정책 시행일이 구조화되지 않았으므로 해당 필드를 추정해 채우지 않는다.

## 신규 데이터 모델

`database/schema.json`은 회사, 서비스, 자산, 방침 스냅샷, 관계를 구분한다. 하나의 자산은 여러 서비스에 연결될 수 있다. `collectors/snapshot.js`는 원문을 SHA-256 주소로 불변 보존하고 수집 이벤트를 `data/snapshots/manifest.jsonl`에 추가한다. 이전 방침의 삭제·추가 판정에는 동일 URL의 두 시점 스냅샷과 검증된 파서가 필요하다.

## SK플래닛 검증

`case-studies/skplanet/services.json`은 수동 보고서의 12개 서비스/사업 행을 근거 등급과 함께 옮긴 후보 목록이다. `node analysis/reverse-discovery/query.js SK플래닛 --format md` 결과와 대조하여 기존 정책 DB에 없는 기관·서비스, 과거 관계, 동일 시스템의 중복 여부를 확인한다. 공개 서비스 후보를 곧바로 사내 자산으로 등록하지 않는다.

`reports/skplanet-initial-comparison.{md,json,csv}`는 수동 보고서의 기관 10개와 기존 SK플래닛 유입 관계를 이름으로 대조한 결과다. 초기 실행에서는 0개가 일치했다. 이는 수집·파싱 공백을 뜻할 수 있으며 관계가 없다는 증거가 아니다.

DetonGap의 `data/domain-resolution/emails.json`, 태그, 실행 앱은 원본 레포에 남아 있다. 이 프로젝트는 이메일/태그 정본을 쓰지 않으며, 필요한 경우 `exports/detongap/`에 검토된 데이터만 내보낸다.

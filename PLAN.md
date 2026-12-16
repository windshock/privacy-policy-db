# 개인정보처리방침 DB 구축 계획

## 목표

공개 개인정보처리방침에서 기업 간 개인정보 처리 관계를 수집하고, **원문 근거와 시점을 확인할 수 있는 DB**로 관리한다. 기업에서 수탁사로 따라가는 조회와, 수탁사에서 원청·서비스를 찾는 역방향 조회를 모두 제공한다. SK플래닛 조사는 첫 검증 사례로 사용한다.

장기 정체성(2026-12-15 재정렬): **기업 간 관계·의존성 인텔리전스(Business Relationship Intelligence, BRI)**. 개인정보처리방침을 중심으로 사업·데이터·시스템 운영 관계를 계속 모으고, 회사 이름 하나로 관련 서비스·공급망·자산을 찾는다. 기술 관계(IP·도메인·인증서)에서 출발하는 ASM과 달리 사업·법적 관계에서 출발해 기술 자산까지 내려간다. 거대한 독립 플랫폼을 새로 만들지 않는다. 이 저장소는 핵심 DB로 두고 `asm`, `spofInCybersecurity`, `secbot`과는 조회 API로 연결한다(네 번째 작업 묶음).

## 현재 기준선 (2026-12-10 확인)

정본 수치와 목록은 `reports/baseline-20261210.{md,json}`(`python3 -m ppdb audit`)에 있다.

- 원문 폴더 `data/domain-resolution/policies/`: 파일 649개 = `.txt` 647개 + 수집 스크립트 2개(`fetcher.js`, `fetcher.py`). README의 "원문 649개"는 정정 대상이다.
- 원문 헤더: 출처 URL이 있는 원문은 647개 중 258개다(`SOURCE URL:` 251개, `Source:` 7개). 별도로 5개는 검색 그라운딩 리디렉트 주소만 있어 원 출처로 쓰지 않는다. 나머지는 출처 URL을 다시 확보해야 한다. 날짜가 붙은 시행일 후보 문구가 있는 원문은 242개다(확정값 아님).
- 원문 품질(휴리스틱 v2): `policy` 580, `not_policy` 58, `unknown` 9. 방침이 아닌 문서의 예로 `(주)CJ ENM 커머스 부문_1.txt`(로그인 화면)가 있다. `(주) 동양.txt`처럼 앞부분은 법적고지이고 뒤에 방침이 있는 문서도 있다. `에스케이플래닛(주).txt`는 전체 방침이 아니라 수탁사 목록 발췌라 `unknown`으로 둔다. 현재 `not_policy` 원문에서 나온 주장은 0건이다.
- 분석 입력 `docs/flow-map/parsed_all_policies_v3.json`: 레코드 687개, 위탁 후보 3,038건, 제3자 제공 후보 820건. 후보 수는 확정 계약 수가 아니다.
  - 55개 레코드는 `source_file`이 `ground_truth` 또는 `ground_truth(resub of <회사>)`인 수동 입력이며 원문 파일이 없다.
  - 레코드에 연결되지 않은 `.txt`는 15개다. 실제 원문 파일을 여러 레코드가 함께 쓰는 경우는 없다. `ground_truth*` 표지는 여러 레코드가 공유한다. 회사명 중복은 5건이다.
  - 위탁 `task` 값: `위탁 업무 (자동추출)` 자리표시자 2,479건, `재위탁` 141건, 값 없음 140건(빈 문자열 124건, 키 없음 16건이며 이 16건에는 `purpose`만 있음).
  - 제3자 제공 `purpose`는 820건 모두 `제3자 제공 (자동추출)` 자리표시자다.
  - 수탁사 268건에 `domain`, `dns_status`, `zombie`, `recovered_by`가 붙어 있다. 좀비 판정은 검증되지 않았다(`docs/known-limitations.md`).
  - 제3자 제공 항목 키는 `recipient`, `purpose`다.
- README의 1,054개는 초기 수집 레코드 수다. `docs/flow-map/n_tier_ecosystem_final_report.md`에 따르면 노이즈 페이지를 퍼지해 줄어들었다. 원본 레포 이력이 단일 커밋이고 그 단계의 목록 파일도 남아 있지 않아, 레코드 단위 대응은 복원할 수 없다.
- 수집일: 원문에 기록되지 않았다. 원문 647개는 모두 원본 레포 `../intranetDomain`의 커밋 `df5e533`(2026-06-30T13:14:22+09:00)에 처음 들어갔고, 현재 파일과 git blob이 일치한다. 이 시각을 수집일 상한으로 쓴다(`data/legacy/origin-provenance.json`).
- 착수 전 코드(2026-12-10, 이후 대체됨): `database/schema.json`은 개념 모델일 뿐이었다. `collectors/snapshot.js`는 새 원문만 해시로 보존한다. `analysis/reverse-discovery/query.js`는 파싱 JSON을 직접 읽는다. `tests/`는 비어 있다. `docs/known-limitations.md`의 대부분(Detonation Engine, 이메일 태그, 미커밋 상태)은 DetonGap 시절 내용이다.
- 실행 환경: Node v20.19.3(내장 `node:sqlite` 없음), Python 3.14.7 / SQLite 3.53.4(JSON 함수, `STRICT` 테이블 지원). Python Playwright 1.58과 캐시된 Chromium 145가 로컬에서 실행된다(2026-12-14 확인). 로컬 디스크 여유는 약 2.7GB다.

## 데이터 원칙

1. **후보와 확인된 사실을 분리한다.** 자동 추출과 레거시 이관은 `candidate`로 들어간다. `verified`는 원문 근거를 첨부한 검토 기록이 있을 때만 붙는다. 미확인 값은 추정해서 채우지 않고 `NULL`과 사유로 남긴다.
2. **주장마다 근거를 남긴다.** 관계 주장은 원문 캡처, URL, 인용문과 문자 위치, 시행일·수집일과 그 근거, 추출기 버전에 연결된다. 근거가 없으면 없다는 상태를 기록한다.
3. **역할을 섞지 않는다.** 위탁·재위탁·제3자 제공·시스템 운영·구축·사업 협력·자산 소유는 서로 다른 관계 유형이다. 사업 관계만으로 개인정보 처리나 현재 운영을 단정하지 않는다.
4. **시점을 보존한다.** 캡처를 덮어쓰지 않는다. 관계의 시작·종료는 직접 저장하지 않고, 관계가 나타난 캡처들의 시점에서 계산한다. 변경은 같은 출처의 두 캡처를 비교한 후보로만 기록한다.
5. **원본과 파생물을 구분한다.** 원문은 SHA-256 주소로 불변 보존한다. DB, 그래프, 보고서는 정해진 명령으로 다시 만들 수 있어야 한다.
6. **원문은 신뢰할 수 없는 입력이다.** 원문에는 연락처 같은 개인정보, 페이지 잡음, 웹에서 복사된 프롬프트 인젝션 문구가 있을 수 있다. LLM으로 추출·검토할 때 원문은 지시가 아니라 데이터로만 다룬다. 저장소는 공개로 유지한다(2026-12-14 결정). 모든 원천이 공개 자료이기 때문이다. 공개 사이트에 없던 내부 정보는 커밋하지 않는다.
7. **자산 결과도 공개 자료로 다룬다(2026-12-15 사용자 결정).** 호스트·IP·대역은 모두 공개 기록(인증서 로그, 공개 DNS, KRNIC)에서 나왔으므로 그림·보고서에 그대로 싣는다. 원시 조회 결과와 HTTP 캐시(`data/assets-private/`)는 크기와 재생성 가능성 때문에 커밋하지 않는다. 대상 서버에는 능동 스캔을 하지 않는다는 원칙은 그대로다.
8. **관측 범위를 결론과 함께 적는다.** 그래프 지표(SPOF, 위탁 깊이)는 수집 범위에 크게 좌우된다. 결과마다 어느 그래프(기업 관계·개인정보 흐름·시스템 의존성)이고 상대 기관 방침 확보율이 얼마인지 함께 적는다.

## 기술 결정

| 항목 | 결정 | 이유 |
|---|---|---|
| DB | SQLite 단일 파일 `data/db/policy.sqlite`. git에서 제외하고 `python3 -m ppdb build`로 재생성 | 로컬 재현이 쉽고 서버가 필요 없다 |
| 사람이 만든 기록 | 검토는 `data/reviews/reviews.jsonl`, URL 탐색 결과는 `data/discovery/policy_sources.jsonl`, 원본 레포 이력은 `data/legacy/origin-provenance.json`에 추가 기록하고 커밋한다. 빌드 때 DB에 재적용한다 | DB는 재생성되지만 검토와 탐색 결과는 다시 만들 수 없다. 주장 ID가 결정적이라 재적용이 가능하다 |
| 구현 언어 | Python 3.11+ 표준 라이브러리만 사용(`sqlite3`, `hashlib`, `json`, `unittest`, `argparse`) | Node 20에는 내장 SQLite가 없고, `better-sqlite3`는 네이티브 빌드 의존성이 생긴다 |
| 코드 위치 | 패키지 `ppdb/`, 실행은 저장소 루트에서 `python3 -m ppdb <명령>` | 기존 Node 스크립트와 분리 |
| 스키마 정본 | `database/migrations/NNNN_*.sql`. `PRAGMA user_version`으로 버전 관리. `STRICT` 테이블, `foreign_keys=ON`, 열거형은 `CHECK`로 제한 | SQL이 실제 정본. `schema.json`은 삭제하고 `docs/data-dictionary.md`에 의미를 기록 |
| 이관 재현성 | 입력 JSON의 SHA-256과 도구 버전을 `import_run`에 기록. 빈 DB에서 같은 입력을 넣으면 같은 ID·같은 행 수가 나와야 함 | 파서를 다시 돌리면 입력이 바뀔 수 있다 |
| ID | 자연키에서 결정적으로 만든다. 문서는 `sha256`, 레거시 레코드는 `<입력해시 앞 12자>:<배열 인덱스>`, 조직은 `canonicalName` 결과, 주장은 `(출처 레코드 또는 캡처, 유형, 상대 조직, 항목 순번)`의 해시 | 반복 적재 결과를 비교할 수 있다. `source_file` 중복이 있어 파일명은 키가 될 수 없다 |
| 회사명 정규화 | `scripts/lib/companyName.js`의 `canonicalName` 규칙을 Python으로 옮기고, 같은 입력에 같은 결과가 나오는지 테스트한다. 정확히 같은 정규화 결과만 같은 조직으로 본다. 그보다 느슨한 유사 이름은 `org_alias`의 `proposed`로만 남긴다 | 다른 법인이 자동으로 합쳐지지 않게 한다 |
| 테스트 | `python3 -m unittest discover tests`. 합성 원문·합성 JSON 픽스처로 적재, 멱등성, FK, 근거 위치 계산을 검사 | 실데이터 없이 CI 수준 검증 |
| 레거시 코드 | 기존 Node 스크립트는 읽기 전용 레거시로 둔다. `query.js`와 `snapshot.js`는 `ppdb query`/`ppdb capture`로 대체한 뒤 README에서 안내를 바꾼다 | 이중 정본을 피한다 |
| 수집기(주력) | Python Playwright로 만든 `ppdb collect`. 도메인별 속도 제한이 있는 단순 대기열을 쓴다. Crawlee는 규모가 커질 때 다시 검토한다. Playwright는 수집 명령에만 필요한 선택 의존성이고, 나머지 `ppdb`는 표준 라이브러리만 쓴다 | 대상이 약 900개 회사라 프레임워크 없이 충분하다. `ppdb`와 언어를 맞춘다 |
| 증거 형식 | 캡처마다 번들 하나: WARC/1.1(표준 라이브러리로 직접 기록. 본문·XHR·PDF 응답), 전체 frame DOM HTML, 표 JSON, 본문 텍스트, 화면 스크린샷, 메타데이터 | 요청·응답·시각을 표준 형식으로 남겨 캡처 근거를 소급할 필요가 없게 한다. 표 구조를 보존해 정규식 파싱 의존을 줄인다 |
| 실행 위치 | 시범(≤ 100 URL)은 로컬에서 실행한다. 전체 수집과 정기 수집은 DFIRtx dev 클러스터의 Job으로 돌린다(새 네임스페이스 `ppdb-collect`, 공식 Playwright Python 이미지, NAS `ppdb/` 폴더의 전용 NFS PV). 클러스터 자원 생성은 착수 전에 사용자 확인을 받는다 | 시범은 빨리 돌려 보고 규칙을 고쳐야 한다. 로컬 디스크는 여유가 적어 대량 수집을 감당하지 못한다. 기존 StorageClass `nfs-zoekt`, `nfs-mlx`는 다른 프로젝트 전용이다 |
| 번들 저장 | `data/captures/<capture_id>/`에 `meta.json`, `text.txt`, `tables.json`을 두고 커밋한다(공개 방침 본문, 작음). WARC·DOM HTML·스크린샷은 `raw/` 하위에 두고 git에서 뺀다. 지금은 로컬, 클러스터 전환 후 NAS에 둔다. `meta.json`에 모든 파일의 SHA-256을 기록한다 | 다른 환경에서도 `build`로 캡처와 주장을 재현할 수 있다. 큰 원본은 해시로 무결성만 연결한다 |
| 수집기(예외 처리) | Ego Lite(로컬 macOS). 자동 수집이 실패한 사례에만 쓰고, 빈 프로필로 사람이 함께 검토한다 | 로그인이 필요 없고 재현성이 중요한 배치 수집에는 맞지 않다 |
| 과거 버전 | 방침 페이지의 "이전 방침" 목록과 Wayback Machine CDX API | 시점별 변경 비교에 필요한 이력을 얻는다 |

## 데이터 모델

관계 하나를 한 행에 담지 않는다. **캡처별 주장(claim)** 을 기본 단위로 두고, 근거와 검토를 별도 테이블에 쌓는다. 기업 간 관계(edge)는 주장을 모은 뷰로 만든다. 같은 관계가 여러 버전의 방침에 나와도 근거가 덮어써지지 않는다. 또 정방향·역방향 조회가 같은 주장·근거 행에 도달한다.

### 테이블

- `organization(org_id, canonical_name, legal_identifier)`
- `org_alias(alias, org_id, status, source)`: `status`는 `accepted`(정확히 같은 정규화 결과), `proposed`, `rejected` 중 하나.
- `service(service_id, name, operator_org_id, note)`, `asset(asset_id, type, value, developer)`, `service_asset(service_id, asset_id)`: 자산 하나가 여러 서비스에 연결될 수 있다.
- `document(sha256, raw_path, bytes, doc_quality, quality_basis)`: 내용 단위 원문. `doc_quality`는 `policy`, `policy_with_noise`, `not_policy`, `error_page`, `wrong_company`, `unknown` 중 하나다.
- `capture(capture_id, sha256, org_id, service_id, source_url, url_basis, collected_at, collected_at_kind, collected_at_basis, effective_at, effective_at_basis)`: 어떤 URL을 언제 수집했다는 사건 하나.
  - `collected_at_kind`: `exact`, `upper_bound`, `unknown`.
  - `url_basis`: `header`, `header_redirect`(검색 리디렉트 주소만 있음), `discovered`, `manual`, `unknown`.
  - `status`: `ok`, `failed`(`failure_reason` 기록, `sha256` 없음).
  - 같은 해시가 여러 시점에 캡처될 수 있다.
  - 새 수집기가 채우는 열: `method`(`playwright`, `ego_lite`, `wayback`, `manual`, `legacy`), `collector_version`, `final_url`, `http_status`, `bundle_path`. 레거시 캡처는 `method=legacy`다.
  - 문서 해시: 새 캡처는 정리한 본문 텍스트의 SHA-256이다. 원 응답 바이트의 해시는 `capture_artifact`에 따로 둔다.
- `capture_artifact(capture_id, kind, sha256, path)`: 번들 구성 파일. `kind`는 `warc`, `dom_html`, `text`, `tables_json`, `screenshot`, `pdf`, `action_log`, `raw_text`(레거시 원문) 중 하나다.
- `policy_source(source_id, org_id, url, discovered_via, domain_match, status, note)`: 방침 URL 후보.
  - `discovered_via`: `legacy_header`, `footer_link`, `known_path`, `sitemap`, `app_store`, `search`, `manual`.
  - `status`: `active`, `candidate`, `rejected`, `gone`.
- `legacy_record(record_id, run_id, idx, company_name, source_file, source_kind, capture_id, raw_json)`: `source_kind`는 `raw_file`, `manual_entry`(`ground_truth*`), `missing_file` 중 하나다.
- `claim(claim_id, run_id, from_org_id, to_org_id, to_name_raw, kind, task, task_status, purpose, data_categories, origin, origin_detail, extractor_version, capture_id, legacy_record_id, source_ref, item_index)`
  - `task_status`: 업무(위탁) 또는 목적(제3자 제공)의 기재 상태. `present`, `placeholder`(파서 자리표시자), `missing`, `not_applicable`.
  - `origin_detail`: 레거시 `recovered_by`(`deep-extract` 등)처럼 출처의 세부 경로.
  - `from`은 방침을 쓴 기업, `to`는 방침에 기재된 상대다.
  - `origin`: `legacy_parser_v3`, `legacy_manual_entry`, `extractor`, `manual_research`.
- `evidence(evidence_id, claim_id, capture_id, quote, char_start, char_end, locator_status)`: `locator_status`는 `exact`, `ambiguous`, `not_found`, `no_raw` 중 하나다.
- `review(review_id, claim_id, decision, reviewer, reviewed_at, evidence_id, note)`: 추가만 한다. 판정은 `verified`, `rejected`, `needs_review`.
- `org_observation(org_id, kind, value, observed_at, source)`: 레거시의 `domain`, `dns_status`, `zombie`, `recovered_by`처럼 관계가 아닌 조직 관측값.
- `import_run(run_id, input_path, input_sha256, tool_version, started_at, counts_json)`
- `change_candidate(change_id, org_id, source_url, prev_capture_id, next_capture_id, to_org_id, kind, change_type, status)`: `change_type`은 `added`, `removed`, `changed` 중 하나다.

### 어휘 (서로 독립된 축)

| 축 | 값 | 비고 |
|---|---|---|
| 관계 유형 `kind` | `outsourcing`, `sub_outsourcing`, `third_party_provision`, `operation`, `construction`, `partnership`, `asset_ownership` | 기존 `candidate` 값은 유형이 아니라 상태이므로 제거 |
| 검토 상태(뷰 `claim_status`) | `candidate`(검토 기록 없음), `needs_review`, `verified`, `rejected` | 가장 최근 `review` 행으로 계산. 이전 계획의 `unverified`는 쓰지 않고 `candidate`/`needs_review`로 표현 |
| 근거 등급(뷰에서 계산) | `primary_located`(원문 인용 위치 확인), `primary_unlocated`(원문은 있으나 위치 미확인), `no_primary`(원문 없음·수동 입력), `secondary`(기사·보도자료 등 2차 자료) | 기존 `A-operation` 같은 등급은 `kind`와 근거 등급으로 나눠 이관 |
| 사례 판정(6단계 전용) | `db_confirmed`, `collection_gap`, `parsing_gap`, `business_only`, `needs_internal_check` | 주장 상태와 별개 |

### 뷰

- `edge`: `(from_org_id, to_org_id, kind)`별로 주장 수, 상태별 수, 최초·최종 캡처 시점(수집일·시행일), 대표 근거를 보여 준다.
- `org_relations`: 조직 기준의 `outgoing`(자기 방침에 기재한 상대)과 `incoming`(다른 기업 방침에 자신이 기재됨)을 같은 `claim_id`로 보여 준다.

### 레거시 이관 규칙

1. 레코드마다 `legacy_record`를 하나 만든다. 중복 `source_file`도 각각 보존한다.
2. `source_file`이 `.txt`이고 파일이 있으면 `document`와 `capture`를 만든다. `ground_truth*`는 `manual_entry`로 두고 캡처를 만들지 않는다. `resub of <회사>`는 메모로 보존한다. 파일이 없으면 `missing_file`로 둔다.
3. 캡처의 URL은 `SOURCE URL:` 헤더가 있으면 `header`, 없으면 `NULL`/`unknown`으로 둔다. 수집일은 원본 레포의 git 이력에서 해당 파일이 처음 커밋된 날짜를 `upper_bound`로, 그 커밋 해시를 근거로 기록한다. git 이력이 없으면 `unknown`이다.
4. 위탁 항목은 `kind=outsourcing`으로 이관한다. 단, `task`가 `재위탁`이면 `kind=sub_outsourcing`, `task=NULL`로 바꾼다. `위탁 업무 (자동추출)`은 `task=NULL`로 바꾼다. `task`가 없고 `purpose`만 있으면 `purpose`에 넣는다.
5. 제3자 제공 항목은 `kind=third_party_provision`, `to=recipient`, `purpose=purpose`로 이관한다.
6. `from`과 `to`의 정규화 결과가 같은 항목은 건너뛴다. 대신 그 건수를 `import_run.counts_json`에 남긴다.
7. 수탁사의 `domain`/`dns_status`/`zombie`/`recovered_by`는 `org_observation`으로 옮긴다. `observed_at`은 `unknown`, `source`는 `legacy_parser_v3`로 둔다.
8. 원문이 있으면 상대 이름(원래 표기, 정규화 표기, 같은 표준명의 별칭)을 원문에서 찾아 `evidence`를 만든다. 일치가 한 곳이면 `exact`, 여러 곳이면 `ambiguous`, 없으면 `not_found`다. `ambiguous`일 때는 주장 유형과 같은 절(위탁·재위탁·제3자 제공)에 있는 위치를 고른다. 이 단계에서는 어떤 주장도 `verified`가 되지 않는다.
9. 문서 품질이 `not_policy`, `error_page`, `wrong_company`인 원문에서 나온 주장도 이관은 한다. 다만 조회 기본값에서는 제외하고 `--include-low-quality`로만 보이게 한다.

## 작업 단계

### 1. 기존 자료 실사와 기준선 고정

- [x] `ppdb audit`: 원문 647개, 레코드 687개, 과거 1,054개의 대응표를 만든다. 다음을 각각 목록으로 낸다: 원문 없는 레코드(수동 입력 55개와 파일 누락 구분), 레코드 없는 원문 15개, 중복 `source_file`, 중복 회사명, 파싱 결과가 빈 레코드. 1,054개 단계의 레코드 목록은 원본 레포 git 이력에서 복원을 시도하고, 복원하지 못하면 그 사실을 기록한다. — 2026-12-10 완료. 1,054개 단계는 복원 불가로 기록
- [x] 원문별 출처 URL(헤더 유무), 수집일 상한(원본 레포 첫 커밋), 시행일 후보 문구를 집계한다.
- [x] 문서 품질 판정 규칙을 만든다. 1차는 휴리스틱(방침 표제어·필수 항목 존재, 오류 화면 문구, 회사명 일치)으로 하고, 판정이 애매한 문서는 수동으로 판정한다. 결과는 `quality_basis`로 남긴다. — 휴리스틱 v2 완료. `unknown` 9개의 수동 판정은 남음
- [x] 레거시 수집·파싱 스크립트의 입력, 출력, 절대경로 의존성을 목록화한다. — 정적 스캔. 다수가 원본 레포·`~/.gemini` 임시 파일 절대경로에 의존해 그대로는 재실행할 수 없다
- [x] 결과와 재현 명령을 `reports/baseline-YYYYMMDD.{md,json}`에 저장한다. README 숫자를 고치고, `docs/known-limitations.md`에서 이 저장소와 무관한 항목을 덜어낸다.

**완료 기준:** 주요 숫자마다 산식과 레코드 집합을 명령 하나로 재현할 수 있다. 원문과 연결되지 않는 레코드와 품질 미달 원문이 각각 목록으로 나온다.

### 2. 근거 중심 DB와 일회성 이관

- [x] `ppdb/` 패키지 골격, `0001_init.sql`, `ppdb init`, 합성 픽스처 테스트를 만든다.
- [x] `canonicalName`을 Python으로 옮기고, 기존 JS 결과와 전체 회사명에서 같은지 대조하는 테스트를 만든다. — 별칭 사전은 `scripts/lib/company_aliases.json`으로 분리해 JS와 공유
- [x] `ppdb import-legacy docs/flow-map/parsed_all_policies_v3.json`으로 위 이관 규칙을 구현한다.
- [x] `ppdb check`로 무결성을 검사한다: FK, 열거형, 모든 주장의 출처(레거시 레코드 또는 캡처) 존재, 근거 위치가 원문 범위 안에 있는지, 입력 건수와 적재 건수 일치(3,038 + 820 − 자기참조 제외 수).
- [x] 같은 입력을 두 번 적재해 ID와 행 수가 같은지 테스트로 확인한다.
- [x] `database/schema.json`을 삭제하고, 의미 설명은 `docs/data-dictionary.md`로 옮긴다.

**완료 기준:** `python3 -m ppdb init && python3 -m ppdb import-legacy ... && python3 -m ppdb check`가 빈 상태에서 성공한다. 모든 주장이 레거시 레코드 또는 캡처와 검토 기록으로 추적된다. `unittest`가 통과한다.

### 3. 수집기 재설계

기존 수집은 검색으로 URL을 찾고, 버튼을 짐작해 클릭하고, 텍스트로 평탄화했다. 그래서 엉뚱한 페이지가 섞였고 출처·시각·표 구조가 사라졌다. 새 수집기는 URL 탐색과 근거 보존을 먼저 해결한다.

- [x] **수집 대상 확장(역방향 시드)** (2026-12-14: 1번 수동 조사 기관, 2번 웹 검색 시드, 3번 SK플래닛 제휴사 142곳 도메인 확인(검색 128곳, Google Play 31곳) 완료. SK플래닛을 방침에 적은 조직 9 → 18곳): 현재 대상은 정보보호 공시 862개사와 그 수탁사다. 그래서 "누가 이 회사에 맡기는가"를 묻는 역방향 조회는 목록 밖의 원청을 찾지 못한다. SK플래닛 수동 조사 기관 10곳 중 수집 원문이 있는 곳은 0곳이고, 9곳은 대상 목록에도 없다(2026-12-10 확인). 조회 대상 수탁사마다 다음으로 원청 후보를 모아 `discover` 대상에 넣는다.
  1. 수동 조사 기관(`case-studies/`)
  2. 수탁사 이름과 서비스명(예: `SK플래닛`, `에스케이플래닛`, `OK캐쉬백`, `시럽`)이 들어간 공개 방침 검색. 검색 결과는 도메인을 확인한 뒤에만 대상으로 쓴다
  3. 제휴처 공개 목록(예: OK캐쉬백 적립처)
  
  확장한 대상에는 시드 출처를 기록해, 커버리지 수치를 공시 목록 기준과 확장 기준으로 나눠 보고한다.
- [x] **URL 탐색** (`ppdb discover`): 1~3번 구현과 전체 실행 완료(2026-12-10, 정적 HTML). 4번 `ppdb appstore`, 5번 `ppdb resolve`(검색 결과는 도메인 확인 후 사용) 완료(2026-12-14). 회사 도메인은 레거시 `DOMAIN:` 헤더와 `data/domain-resolution/` 결과에서 가져온다. 아래 순서로 찾고, 찾은 경로를 `policy_source.discovered_via`에 남긴다.
  1. 레거시 `SOURCE URL:` 헤더(251개)
  2. 홈페이지 푸터의 "개인정보처리방침"/"개인정보 처리방침"/"Privacy Policy" 링크
  3. `sitemap.xml`과 흔한 경로(`/privacy`, `/policy/privacy` 등)
  4. 앱 서비스는 Google Play 등록정보의 방침 URL
  5. 검색 엔진. 위 경로로 못 찾은 경우에만 쓴다. 결과 URL이 회사 도메인(또는 확인된 그룹 공통 방침 도메인)과 맞지 않으면 `candidate`로만 두고 수동 확인한다.
- [x] **페이지 캡처** (`ppdb collect`, 2026-12-14. 위탁·제공 목록 첨부(PDF·현황 페이지)는 `ppdb attachments` → `collect --via attachment`로 수집):
  - 클릭을 짐작하기 전에 모든 frame의 DOM을 숨김 요소까지 포함해 저장한다. 아코디언·탭 내용은 대개 이미 DOM 안에 있다.
  - DOM에 없는 내용이 XHR이나 PDF로 오는 경우에만 해당 탭·링크를 연다. 연 경로는 `action_log`에 기록한다.
  - 평탄화하기 전에 `<table>`을 행·열 JSON으로 추출한다. 수탁사·업무 열을 그대로 보존한다.
  - 본문·XHR·PDF 응답과 시각을 WARC로 기록한다. 번들을 저장한 뒤 `ppdb capture`로 DB에 등록한다(`collected_at_kind=exact`).
- [x] **과거 버전** (2026-12-14: '이전 방침' 링크·선택 목록 수집 `ppdb versions` 구현, SK플래닛 사례 기관에 적용. 링크 문구의 적용 시작일을 시행일로 사용. PDF 버전은 `pdftotext`로 수집(행복나래 12개). `ppdb wayback`으로 SK플래닛 OK캐쉬백 방침 2015~2026 연 1회 보관본 10개 수집): 방침 페이지의 "이전 방침" 선택 목록이나 링크를 버전마다 별도 캡처로 저장한다. 표시된 시행 기간을 `effective_at` 후보로 기록한다. Wayback Machine CDX API의 보관본은 `method=wayback`으로 두고, 보관 시각을 수집일로 기록한다.
- [x] **수집 예절과 실패 처리** (`ppdb collect`: 도메인별 대기, User-Agent에 `ppdb-collect/<버전>`, 403·캡차는 실패로 기록):
  - 도메인별로 초당 1회 이하로 요청한다. User-Agent는 브라우저 기본값에 수집기 식별자(`ppdb-collect/<버전>`)를 덧붙인다.
  - WAF 차단, 캡차, 로그인 요구는 우회하지 않는다. 실패 사유를 기록하고 예외 처리 대상으로 넘긴다.
  - 수집 실패와 품질 미달은 캡처 상태로만 남긴다. 관계 종료로 해석하지 않는다.
- [x] **예외 처리 경로 (Ego Lite)** (2026-12-14, `ppdb ego-capture`. 텔레메트리: 충돌 미니덤프와 오류 이벤트를 Sentry(`ingest.us.sentry.io`)로 보낸다. 앱 번들에서 다른 분석 수집 주소는 찾지 못했다. 미니덤프에 페이지 메모리가 들어갈 수 있으므로 공개 방침 페이지에만 쓰고, 빈 프로필을 유지한다. 찾은 URL은 `policy_sources.jsonl`에 남아 다음 정기 수집에서 다시 시도된다):
  - 사내 PC 설치 전에 텔레메트리와 권한을 확인한다.
  - Chrome 프로필을 가져오지 않고 빈 전용 프로필만 쓴다. 원문의 프롬프트 인젝션이 로그인 세션을 악용할 수 없게 하기 위해서다.
  - 에이전트가 실행한 스니펫과 클릭 경로를 `action_log`로 번들에 넣고 `ppdb capture --method ego_lite`로 등록한다.
  - 여기서 찾은 URL과 경로는 가능한 한 `ppdb collect` 규칙으로 옮겨 다음 수집부터 자동화한다.
- [x] **클러스터 실행** (2026-12-14, `deploy/k8s/`):
  - 수집 이미지와 Job 매니페스트를 만들고, NAS `ppdb/` 폴더용 PV/PVC를 만든다.
  - 번들은 클러스터에서 만들고 해시를 검증한 뒤 로컬로 가져온다. 큰 파일은 `kubectl exec -i` 표준입력으로 옮기지 않는다(약 32 KB에서 잘림).
- [x] **시범 수집**(로컬, 2026-12-14, 55개사 `reports/pilot-20261214.md`): 50개 회사로 먼저 돌린다. 역방향 시드 URL을 먼저 넣는다. 업종을 섞고, 레거시에서 노이즈·누락이 있었던 회사와 SK플래닛 관련 기관을 포함한다. 레거시 원문과 비교해 다음을 보고한다: URL 확보율, `doc_quality=policy` 비율, 표 추출 성공률, 실패 사유 분포.

**완료 기준:** 시범 50개 회사에서 모든 캡처에 URL 탐색 경로, WARC, 수집 시각, 번들 해시가 남는다. 방침 문서 비율과 표 추출률이 레거시보다 높거나, 그렇지 않으면 그 원인이 보고된다. 같은 회사를 다시 수집하면 새 캡처가 추가되고, 내용이 같으면 같은 문서 해시를 가리킨다. 이후 전체 대상을 수집한다.

### 4. 추출 정확도와 검토 흐름

- [x] (`table-v2`·`text-v1`, 2026-12-14) 새 추출기(`origin=extractor`)는 위탁·재위탁·제3자 제공 규칙을 분리하고, 주장마다 인용문과 문자 위치를 함께 출력한다. 새 캡처에서는 `tables_json`의 표 구조를 먼저 쓰고, 표가 없을 때만 본문 텍스트 규칙을 쓴다. 추출기 버전을 주장에 기록한다. 레거시 주장은 지우지 않고 둘을 비교한다.
- [x] (2026-12-14, AI 판정: 정밀도 90.0% [84.2–93.8%] `reports/precision-table-v1-20261214.md`, 재현율 90.7% [87.6–93.1%] `reports/recall-20261214.md`, 수집 공백 5/30) 검토 표본을 정한다. 주장은 최소 150건(위탁 60, 재위탁 30, 제3자 제공 60)이고, 최소 30개 원문과 5개 이상 업종에서 층화 추출한다. 별도로 원문 30개는 전수 수작업 주석을 달아 누락률을 잰다. 정밀도와 누락률은 95% 신뢰구간과 함께 보고한다. 기존 검증 보고서(`verification_report_v3.md` 등)는 참고 자료로만 쓰고, 그 수치를 현재 파서 성능으로 재사용하지 않는다.
- [x] `ppdb review <claim_id> --decision verified|rejected|needs_review --evidence <id> --note ...`로 검토 기록을 추가한다. `verified`는 근거를 지정해야만 기록된다. — `--quote`로 원문 인용을 주면 위치를 계산해 근거를 만든다

**완료 기준:** 조회 결과에서 검토 상태와 근거 등급이 구분된다. 표본의 판정과 원문 위치를 DB에서 다시 열어 확인할 수 있다.

### 5. 양방향 조회와 시점별 변경

- [x] (2026-12-14: `--as-of`는 수집일 기준 출처별 최신 캡처, `--effective-on`은 시행일 기준 그날 시행 중이던 버전) `ppdb query <회사> --direction incoming|outgoing|both --kind ... --status ... --as-of <날짜> --format md|json|csv`. `--as-of`는 그 날짜 이전 캡처 중 가장 최근 것만 쓴다.
- [x] 결과에 업무, 관련 서비스, 근거 인용, URL, 시행일·수집일(종류 포함), 검토 상태, 근거 등급을 표시한다. 값이 없으면 공란 대신 사유(`placeholder`, `no_raw`, `unknown` 등)를 표시한다. — 관련 서비스는 6단계 이관 후 표시
- [x] (CronJob `ppdb-weekly`, 월 03:00 KST. 결과는 `deploy/k8s/sync.sh` 후 맥에서 커밋) 정기 수집: `ppdb collect`를 주기적으로 실행할 클러스터 CronJob을 둔다. 수동 원문은 `ppdb capture <파일> <URL> <회사> [--effective-at]`로 등록한다. 기존 `data/snapshots/` 해시 저장소 형식은 유지한다.
- [x] (`ppdb diff <회사>`, 2026-12-14. 방침 계열 = 호스트 + 날짜 접미사·쿼리를 뺀 경로) `ppdb diff <org> <url>`: 같은 URL의 연속 캡처 두 개에서 같은 추출기 버전으로 뽑은 주장을 비교해 `change_candidate`를 만든다. 수집 실패, 품질 미달, 추출 실패인 캡처는 비교에서 빼고 관계 종료로 해석하지 않는다.
- [x] (2026-12-14: `ppdb export-legacy` → `docs/flow-map/db_export_policies.json`+`.meta.json`, 생성기에 `PPDB_POLICIES_JSON`/`PPDB_OUT_SUFFIX` 추가, 결과는 `*_db.*`. 레거시 산출물은 비교용으로 둔다) 기존 그래프·위험도 산출물을 DB 기준으로 다시 만든다. 산출물에 입력 `import_run`과 계산 규칙을 기록한다.

**완료 기준:** 같은 기업을 정방향·역방향으로 조회하면 같은 `claim_id`와 근거에 도달한다. 합성 픽스처의 두 버전 방침에서 변경 후보를 재현할 수 있다.

### 6. SK플래닛 사례로 검증

- [x] `case-studies/skplanet/services.json`을 `service`/`asset`/`claim(origin=manual_research)`으로 옮긴다. 기존 `evidence_class`는 `kind`와 근거 등급으로 나눈다.
- [x] (`ppdb case-report`, 2026-12-14) 수동 조사 S01~S12와 DB의 SK플래닛 `incoming`·`outgoing`을 서비스·기관·관계 유형별로 대조한다. 이름 대조에서 일치하지 않은 10개 기관은 원문 수집 공백인지 파싱 공백인지 구분한다.
- [x] (2026-12-14, `ppdb case-timeline` → `reports/skplanet-case-timeline-20261214.md`. SKT 과거 버전 105개와 첨부 PDF, SK가스·행복커넥트 Wayback, 세이브더칠드런 위탁현황 페이지를 수집해 확인) 행복커뮤니티, 행복충전, 기부금 처리처럼 방침에 처리 업무가 나오는 사례부터 원문과 시점을 검증한다. 구축·공동사업은 `construction`/`partnership`으로 유지한다.
- [x] (2026-12-14: 보고서 §7의 공개 식별자를 `asset`/`service_asset`으로 적재. 공유 자산: OK캐쉬백 앱 내 기부·결제 기능 = S07·S09·S10. 해피해빗·에코얼라이언스는 S03 자산 식별자가 없어 미확인) 해피해빗·에코얼라이언스, 여러 기관의 OK캐쉬백 기부처럼 같은 시스템일 수 있는 행은 서비스와 자산을 나눠 검토한다.
- [x] (2026-12-14, 같은 보고서의 '내부 확인 항목'. 판정은 바꾸지 않고 행마다 확인할 내부 자료를 적었다) 공개 자료로 확인할 수 없는 현재 계약, 운영 책임, 내부 자산대장 등록 여부는 `needs_internal_check`로 두고, 내부 확인 항목을 보고한다.

**완료 기준:** 사례 행마다 사례 판정(`db_confirmed`, `collection_gap`, `parsing_gap`, `business_only`, `needs_internal_check`) 하나와 그 근거가 붙는다. 공개 근거만으로 보안관리 누락을 확정하지 않는다.

## 두 번째 작업 묶음 (2026-12-14 재검토)

목표는 SK플래닛 역방향 조회에서 "원문으로 확인된 원청"을 처음으로 보는 것이다. 가장 짧은 경로부터 진행한다.

1. **시드:** 수동 조사 보고서에 있는 기관 방침 URL을 `data/discovery/seeds.jsonl`로 옮긴다(`discovered_via=manual`, 출처는 보고서 절). 대상은 밀알복지재단, 플랜코리아, 세이브더칠드런, SK가스 행복충전, SKT, 크레파스솔루션, 행복얼라이언스 등이다. 레거시 문서 품질 `unknown` 9개의 수동 판정도 이때 `data/legacy/quality_overrides.jsonl`로 기록한다.
2. **수집기:** `ppdb collect`를 만든다(위 "번들 저장" 결정). 합성 페이지로 테스트한 뒤, 시드와 시범 대상 50개사를 로컬에서 수집한다.
3. **표 기반 추출기:** 새 캡처의 `tables.json`에서 위탁·재위탁·제3자 제공 표를 찾아 주장을 만든다(`origin=extractor`). 업무·목적 열과 원문 위치를 함께 남긴다. 표가 없으면 목록형 텍스트 규칙을 쓴다.
4. **SK플래닛 사례:** `services.json`을 `service`/`claim(origin=manual_research)`으로 옮긴다. S01~S12와 C01~C08 각각에 사례 판정을 붙인 보고서를 만든다.
5. **사용자 확인이 필요한 것:** 전체 수집을 위한 클러스터 네임스페이스·NAS PV 생성. 시범 결과를 보고 요청한다.

진행 상황(2026-12-14):

1. 완료. 레거시 품질 수동 판정 9개(`data/legacy/quality_overrides.jsonl`). 역방향 시드 18개(방침 URL 11개, 도메인 7개).
2. 완료. `ppdb collect`(WARC·표·숨김 DOM 텍스트, 실패 기록). `discover --render`로 JS 푸터 사이트 132곳의 링크를 추가로 찾았다(URL 후보 444 → 566 / 924, `reports/discovery-render-20261214.md`). 시범 55개사 수집 결과(`reports/pilot-20261214.md`):
   - 캡처 51/55 성공. 실패는 403 2건(우회 안 함), 417 1건, 시간 초과 1건이다.
   - 방침 문서 비율은 49/51로, 레거시(46/50)보다 높다.
   - 51곳 중 35곳의 관계 표에서 주장이 나왔다.
   - 업무·목적이 채워진 주장이 2,423 / 2,579건(94%)이다. 레거시는 18 / 382건(5%)이었다.
3. 완료. 표 추출기 `table-v1`. 머리글만 있는 표와 본문 표 연결, 수탁자·재수탁자 열, 2단 머리글을 처리하고, 쿠키·보유기간 표는 거른다. 주장 30건 무작위 표본을 눈으로 보고 오류 유형(쿠키 표, 기간 셀)을 고쳤다. 정식 정밀도 측정(150건)은 4단계에서 한다.
4. 완료. SK플래닛 사례 22행 판정(`reports/skplanet-case-verdicts-20261214.md`): `db_confirmed` 4(S01, S09, S10, S11), `business_only` 16, `collection_gap` 2(솔레오: 사이트에 방침 링크 없음, 행복그린넷: 도메인 미확인). 수동 조사가 가장 강한 근거로 분류한 4건과 일치한다.
5. 전체 1회 수집은 로컬에서 완료했다(2026-12-14, `reports/db-status-20261214.md`). 시범 측정에서 번들 1개가 약 0.45MB(원본 포함)여서 로컬 디스크로 충분했다. 결과:
   - active URL 404개 중 381개를 수집했다. 새 캡처는 모두 507개(성공 478개)이고, 원문이 있는 조직은 424곳이다.
   - 새로 추출한 주장은 21,520건이다. 업무·목적이 채워진 비율은 94%로, 레거시의 4%보다 훨씬 높다.
   - 버전 변경 후보는 565건이다(`ppdb diff`).
   - 추가로 시행일 추출(`effective_at`), `retable`, `text-v1` 대체 추출, 웹 검색 역방향 시드(모두의후원·SK엠앤서비스·예스24, SK플래닛 OK캐쉬백 방침 현행과 과거 9개 버전)를 더했다.
   - 대기: 정기 수집(CronJob)을 위한 클러스터 네임스페이스·NAS PV 생성은 사용자 확인이 필요하다.

## 세 번째 작업 묶음 (2026-12-14, 사용자 결정 반영)

사용자 결정: 클러스터 자원은 만들어 진행, 누락률은 직접 측정, 제휴사 도메인은 검색·앱 분석으로 확인, PR은 병합, 맥 작업은 최소화, 저장소는 공개 유지.

1. 완료. DFIRtx `ppdb-collect` 네임스페이스·NAS PV·동기화 파드·Job 템플릿·주간 CronJob(`deploy/k8s/`). 맥의 원본 증거 180MB를 해시 확인 후 NAS로 옮기고 삭제했다. 주간 CronJob을 수동으로 한 번 돌려 확인했다(612건 재수집).
2. 완료. 누락률(재현율) 90.7%(95% CI 87.6–93.1%), 30개 원문·상대 430개, AI 주석. 수집 공백 5/30. `inline-v1` 추가 후 91.4%.
3. 완료. 사람 확인 목록 `reports/verification-checklist-20261214.md`.
4. 완료. Ego Lite 0.6.5.30 설치(공증 확인). 첫 온보딩에서 Chrome 데이터를 가져오는 바람에 Ego Lite 데이터 폴더와 캐시를 지우고 다시 온보딩했다(새 프로필의 저장 비밀번호·기록·확장 0 확인). `ppdb ego-capture`로 403 사이트 10곳을 캡처했다: 모두 HTTP 200, 9곳이 방침, 캡차 없음. 나머지는 클러스터 재수집에서 이미 성공했다. 원본(DOM·실행 스크립트)은 NAS로 옮겼다.
5. 완료. 제휴사 도메인: 검색으로 128곳, Google Play 앱 상세로 방침 31곳. SK플래닛을 방침에 적은 조직 9 → 18곳.
6. 완료. PR #1–#4 병합.
7. 추가 개선: 페이지마다 작업 프로세스를 격리하고 시간 초과 시 종료(무한 루프 페이지 대응), 재수집 중복 제거(`dedupe-bundles`), 실패 URL 재시도(`--retry-failed`), 4xx지만 본문이 방침인 응답 수용, 공유 원문 경로 오류 수정(마이그레이션 0004).

## 네 번째 작업 묶음 (2026-12-15, 외부 검토 두 건 반영)

외부 검토 두 건과 이 세션의 검토를 합쳐 방향을 다시 정했다. 검토가 인용한 수치(성공 캡처 1,536, 추출 주장 약 11.3만, 업무·목적 확보율 96.3%, `verified` 10)는 저장소와 일치함을 확인했다.

### 현재 위치 (2026-12-15 측정)

| 지표 | 값 | 산식 |
|---|---|---|
| 상대 기관 | 7,573곳 | 추출 주장의 `to_org_id` 고유 수 |
| 그중 자체 방침 확보 | 203곳 (2.68%) | 새 수집기 성공 캡처가 있는 조직 |
| 허브 후보(원청 5곳 이상, 공공기관 이름 제외) | 224곳, 확보 51곳 | 고유 `from_org_id` 수 기준 |
| 허브 후보(원청 10곳 이상) | 83곳, 확보 30곳 | 같음 |
| 원청 방침에 재수탁자까지 적힌 주장 | 10,508건 | `kind=sub_outsourcing`이고 `origin_detail.parent`가 있음 |
| `verified` 주장 | 10건 | `claim_status` |
| 상대 기관 원청 수 상위 | NICE평가정보 76, KT 43, 국세청 41, 토스페이먼츠 34, LG유플러스 33, 카카오 33, CJ대한통운 32, 금융결제원 31, 다우기술 31, KCB 29 | 그래프 안정성 측정의 첫 기준선 |

판단:
- 그래프는 사실상 1차와 일부 2차에서 멈춰 있다. 새로 발견된 수탁사가 다음 수집 대상으로 자동으로 들어가지 않는다(주간 CronJob은 이미 아는 URL만 다시 수집한다).
- 이 상태에서 중심성·위탁 깊이를 계산하면 실제 위험보다 **수집 범위의 편향**을 잴 가능성이 크다. 그래프 안정성을 재기 전에는 SPOF 순위를 결론으로 쓰지 않는다.
- 자산 인텔리전스는 새로 개발할 기능이 아니다. 이미 실무 성과가 나왔다(아래). 검증하고 정기 운영할 대상으로 재분류한다.

### 세 그래프를 구분한다

허브 수탁사의 방침을 모아도 N차 위탁이 자동으로 입증되지는 않는다. B가 C에 맡기는 업무가 A에게서 받은 개인정보의 재위탁이라는 보장이 없다. 그래서 그래프를 셋으로 나누고, 조회·분석 결과마다 어느 그래프인지 적는다.

| 그래프 | 의미 | 근거로 인정하는 것 |
|---|---|---|
| 기업 관계 그래프 | 공개자료에서 확인된 기업 간 관계 | 모든 주장(위탁·제공·사업 관계·사례 조사) |
| 개인정보 흐름 그래프 | 데이터 처리와 재위탁 경로가 입증된 관계 | A의 방침이 B를 수탁자로, C를 그 재수탁자로 함께 적은 경우(`sub_outsourcing` + `parent`). B 자신의 방침에 C가 나온 것만으로는 A→B→C 흐름이 아니다 |
| 시스템 의존성 그래프 | 실제 서비스 운영과 기술적 의존관계 | `service`·`asset`·`service_asset`, 자산 인텔리전스 결과 |

- 경로 질의(`ppdb query --via`, 공급망 영향도)는 기본값을 개인정보 흐름 그래프로 하고, 기업 관계 그래프로 넓힌 결과는 별도 표시한다.
- 시스템 의존성 그래프는 서비스↔자산 연결과 근거 종류를 남긴다. 호스트·IP는 공개 기록에서 나온 값 그대로 쓴다(원칙 7).

### 우선순위

**P0: 정확도, 미확인 후보 분리, 허브 수집 순환 자동화**
- [ ] 사례 판정에 `unconfirmed_candidate`를 추가한다. SK플래닛 관여 자체가 확인되지 않은 후보 행(C01~C10, `kind` 없음)은 `business_only`로 세지 않는다. 현재 `business_only` 16개 중 9개가 이 경우다.
- [ ] 관계 정확도: 상대 기관 이름 정규화와 잡음 이름(직책·업무 문구·항목명) 필터를 허브 후보부터 점검한다. 허브 하나의 이름 오류가 여러 원청으로 퍼지기 때문이다.
- [ ] 허브 수집 순환: 매주 수집 후 `ppdb hubs`가 방침이 없는 상대 기관을 점수로 골라 도메인을 찾고(`resolve`·`appstore`) 수집 대상에 넣는다. 공공기관·잡음 이름은 거른다. 점수 기준:
  1. 연결된 **고유** 원청 수(같은 원청의 반복 버전으로 가중되지 않게)
  2. 서로 다른 업종에 걸친 연결 수
  3. 재위탁 근거(`sub_outsourcing` + `parent`)가 걸린 정도
  4. 처리 업무의 중요도(결제·인증·신용·고객센터 > 배송·발송)
  5. 기존 수집 범위의 공백(업종·규모 편향 완화)
- [ ] **수집 전략 비교 실험**: 같은 수집 예산(예: 각 50곳)으로 (가) 허브 점수 상위, (나) 업종별 층화 무작위 표본을 수집하고, 수집 1곳당 새로 생긴 개인정보 흐름 경로와 검증된 신규 관계 수를 비교한다. 허브 우선이 더 효율적이면 확대하고, 아니면 업종·서비스별 수집으로 바꾼다. 결과는 `reports/`에 남긴다.
- 완료 기준: 허브 후보 상위 83곳 중 방침 확보율이 측정·보고되고, 주간 실행이 사람 지정 없이 새 허브를 수집 대상으로 넣는다. 실험 결과 보고서가 있다.

**P1: 사업정보 통합, 서비스·자산 매핑 정기 실행**
- [ ] 보도자료·사업 실적·제휴 공지를 근거로 하는 사업 관계 주장(`origin=business_source`, `kind=construction|partnership|operation`)을 넣는다. 방침에 없는 관계(`business_only` 행)를 채우는 유일한 공개 경로다. 검색 결과는 도메인·발행처를 확인한 뒤에만 쓴다.
- [ ] 서비스별 관계 매핑: 주장의 서비스 열과 사례 서비스를 `service`로 정규화해 기업 단위에서 정보시스템 단위로 내린다.
- [ ] 자산 인텔리전스 정기 운영(`ppdb assets`, `ppdb assets-guess`, `ppdb assets-bands`): 대상 회사가 걸린 서비스가 새로 생기거나 바뀌면 다시 돌리고, 지난 실행보다 **새로 생긴 후보만** 리포트로 낸다. 원시 결과는 NAS의 `data/assets-private/`에 두고, 요약 그림·보고서는 저장소에 둔다.
- [ ] 내부 대조: 결과를 내부 자산대장·IP 대역과 맞춘다. 내부 자료 자체는 이 저장소에 넣지 않는다.

**P2: 그래프 안정성, 공급망 영향도, 주간 변경 리포트**
- [ ] 그래프 안정성: 수집 범위를 넓힐 때마다 원청 수 상위 SPOF 후보의 순위 변화(상위 20의 순위 상관, 새로 들어오고 나간 기관)를 잰다. 위 표의 상위 10이 첫 기준선이다. 기존 레거시 위험도 분석이 관측 편향에 얼마나 영향을 받았는지도 이것으로 판단한다.
- [ ] 공급망 영향도: "수탁사 X에 사고가 나면 영향받는 원청"을 개인정보 흐름 그래프 기준으로 내고, 기업 관계 그래프로 넓힌 결과는 별도 표시한다.
- [ ] 주간 변경 리포트: `change_candidate` 중 신규 위탁·종료·운영 변경을 주간 실행 끝에 요약한다. 수집 실패·품질 미달은 종료로 세지 않는다(기존 원칙).

**P3: 조회 API·MCP와 기존 보안 도구 연계**
- [ ] 읽기 전용 조회 API와 MCP 서버(회사·서비스·경로 질의, 근거 인용 포함).
- [ ] `asm`(자산), `spofInCybersecurity`(SPOF), `secbot`(질의응답)과 연결한다. 내부 자산 자료와의 결합은 내부 도구 쪽에서 한다.

### 성과 지표

수집 건수보다 아래 지표로 진척을 본다. 매주 실행 끝에 `ppdb stats`에 넣는다.

| 지표 | 정의 | 2026-12-15 기준 |
|---|---|---|
| Hub Coverage | 허브 후보(원청 10곳 이상) 중 방침 확보 비율 | 30/83 |
| Verified Relationship Yield | 수집 1곳당 새로 `verified`된 관계 수 | 측정 전(`verified` 10) |
| Verified N-tier Paths | 근거가 있는 다단계 위탁 경로(A→B→C, 개인정보 흐름 그래프) 중 검증된 수 | 후보 10,508건, 검증 0 |
| Graph Stability | 수집 범위 확대 전후 SPOF 상위 20의 순위 상관 | 기준선만 있음 |
| Asset Discovery Yield | 기존 자산관리에 없던 것으로 확인된 자산 수 | 사용자 확인 1건(rbt.nate.com), 확인 대기 다수 |
| Change Detection | 주간 신규·종료 위탁 탐지 수와 그중 확인된 수 | 변경 후보 2,980건, 확인 0 |

### 자산 인텔리전스의 검증된 성과 (2026-12-14)

공개 자료만 썼다(방침 원문, Google Play, crt.sh, 공개 DNS, RIPEstat, RDAP, KRNIC WHOIS). 대상 서버에는 rbt*.nate.com 세 곳에 443번 연결을 한 번씩 시도한 것 외에는 접속하지 않았다. 그림: `docs/overview/skplanet-{chain,stack,layers}.png`.

- **대상 명의 인증서 검색이 가장 효과적이었다.** 조직명(O=SK Planet)으로 발급된 OV 인증서에서 남의 브랜드 호스트가 나온다. 사용자가 몰랐던 자산 1건(rbt.nate.com, SKT INFRA 211.234.244.0/23)이 여기서만 나왔다. 방침 원문·Play 검색·DNS/WHOIS는 아는 것을 다시 확인하는 데 그쳤다.
- **와일드카드·DV 인증서 뒤의 호스트는 사업 맥락 단어로 이름을 만들어 찾는다**(`ppdb assets-guess`, `case-studies/skplanet/hostname_hints.json`). 저장소 안의 단어만으로 AIR 진입점(air.skplanet.com)을 다시 찾았고(방법 검증), 문맥 대조로 행복커넥트 도메인의 NUGU 관리 서버(nuguadmin.happyconnect.co.kr)가 AIR·문자매니저·V컬러링과 같은 211.188.213.0/24에 있음을 찾았다. 와일드카드 DNS인 도메인은 무작위 이름 기준선으로 걸러야 한다(happyconnect.co.kr에서 689건이 거짓 후보였다).
- **대상이 쓰는 대역으로 거르기(`ppdb assets-bands`, 2026-12-15).** 세 가지 공개 근거로 대상이 쓰는 /24를 만든다: 대상 명의 인증서(최근 2년 갱신), 도메인 등록인(KISA WHOIS 등록인이 SK플래닛), IP 등록 정보에 대상 이름. 클라우드·CDN과 사설 IP는 빼고 ASN 단위는 쓰지 않는다(통신사 전체라 너무 넓다). 다른 경로로 찾은 호스트 중 그 대역 안에 있는 것만 남기면, 143개 중 AIR·NUGU 관리 서버·V컬러링 등 소수만 남았다. 대역 7개, SK플래닛 등록 도메인 8개. 공개 DNS가 사설 IP로 답하는 호스트(내부 주소 노출)도 함께 보고한다. WHOIS(43번 포트)는 클러스터에서 막혀 있어 이 명령은 맥에서 돌린다(조회 결과는 `whois-cache.json`에 쌓는다).
- **근거 등급(2026-12-15).** `ppdb assets-bands`가 호스트마다 등급을 붙인다.
  - A: 호스트 자체가 근거(대상 명의 인증서, 도메인 등록인, IP 등록 정보)
  - B: A와 같은 /24(클라우드·CDN 아님)
  - C: 이름 형제. 같은 등록 도메인, 환경·역할 접사(stg, dev, download, api, admin 등)를 뗀 핵심 이름이 같고, 형제 중 하나가 A·B. 흔한 이름(www, api, admin 등)과 4글자 미만은 제외. CDN 뒤 호스트는 IP로 판정하지 않고 이름 형제로만 C까지 간다. 근거 대역 바로 옆 /24는 형제 조건과 함께일 때만 C의 보조 근거로 적는다
  - 참고: 인접 /24에만 있음(판정에 쓰지 않음)
  - 2026-12-15 결과: A 27, B 6, C 3(nuguadmin-download: CDN 뒤, stg-nuguadmin: 인접 대역, m.boss.skplanet.com). 운영자 문구 검색을 더한 뒤 A 35, B 10, C 3, 참고 1(대역 12개).
  - 정밀도(2026-12-15): SK플래닛 보안 담당자(사용자)가 탐색기에 나온 A·B·C 호스트를 직접 보고 모두 SK플래닛 자산이라고 확인했다. A·B·C 모두 거짓 양성 0이다. 다만 사람 눈으로 확인한 것이므로 자산대장과 대조한 측정은 아니다. 재현율(놓친 자산 비율)은 아직 모른다.
- **서비스 이름 출처와 같은 서비스 묶음(2026-12-15).** SK가스→행복충전, SK텔레콤→컬러링이 이어지지 않은 것은 우연한 누락이 아니라 구조 문제였다. 방침의 서비스 열이 비어 있거나 "이동전화, WCDMA, LPWA…"처럼 너무 넓으면 서비스 이름이 없어 검색·호스트 연결이 끊겼다. 이제 `services()`가 이름 출처를 남긴다. 출처는 column(서비스 열), task(업무 문구의 서비스어, 예: "컬러링 서비스 운영"), case(사례 파일), case+policy(사례 행과 같은 회사의 서비스 열 없는 방침 주장을 합친 것)이다. 회사마다 서비스 이름이 다른 같은 서비스(뮤직벨링·V컬러링·컬러링)는 `ppdb assets-aliases`가 후보만 만든다. 근거는 같은 운영자 페이지 호스트를 공유하거나 3글자 이상 핵심어가 같은 것이다. 잘못 묶으면 관계가 부풀려지므로 사람이 확인한 묶음만 `case-studies/skplanet/service_aliases.json`에 넣는다. 그림에서 확정 묶음은 실선, 후보는 점선으로 그린다.
- **앱 경로(2026-12-16, 시범).** `ppdb assets-apps`가 서비스 목록에서 Play 앱을 고른다(개발사가 상대 기관·대상과 맞는 앱, 대상 명의 개발자 페이지 포함). 크고 최근에 관리되는 앱은 이미 알려진 자산이라 빼고, 작거나 방치된 앱부터 본다. `ppdb assets-apk`가 클러스터에서 공개 APK(APKPure, apkeep)를 받아 문자열에서 호스트 이름만 뽑는다(디컴파일·실행 없음, 변조 대비 서명 해시 기록). 공개 DNS에서 풀리는 것만 `assets-bands` 판정에 넣는다. 시범 5개 앱(받기 성공 4) 결과: 새 등급 호스트 1건, `vas.sktelecom.com`(B, 넘버플러스II 앱, AIR·NUGU 관리 서버·V컬러링과 같은 SK플래닛 대역 211.188.213.0/24). 사용자가 내부 자산 조회로 SK플래닛 자산임을 확인했다(2026-12-16, 내부 정보는 저장소에 적지 않음). 에어 앱의 `*.sktair.com`은 AWS라 대역으로 판정할 수 없고, `vas.moent.com`·`vasstg.moent.com`은 공개 DNS에 없다. 내려간 앱은 Wayback에 보관된 Play 상세 페이지로 찾는다. 대상 앱의 패키지 접두어(com.skplanet., com.skt.skaf. 등, 남의 앱과 겹치면 한 단계 좁힘)로 보관본을 찾고, 보관본의 개발사가 대상일 때만 남긴다(16개: 티맵택시 기사용, 트럭킹, Syrup오더, T store books 등). APKPure에서 받은 것은 7개. 2차 결과: `creport.skplanet.co.kr`(A, 도메인 등록인 SK플래닛, 내려간 Pickat SG·트럭킹 앱)이 새로 나왔고, 이 호스트가 새 근거 대역 1.234.67.0/24(SK브로드밴드)를 열어 같은 대역의 SK플래닛 명의 인증서 호스트 3개(oneid.skplanet.com 등)가 B가 됐다. 대역 12 → 13. 티맵택시·Pickat 서버 이름은 공개 DNS에서 이미 사라졌다. 사용자 확인(2026-12-16): creport는 도메인만 살아 있고 서버는 내린 것으로 보인다. 그래서 근거가 도메인 등록인 호스트 1건뿐인 대역은 B를 주지 않고 참고(note)로 내렸다(`weak_band`). 등록인은 도메인 단위 근거라 서버를 내린 뒤 남은 DNS 레코드로도 대역이 열리기 때문이다. 이런 레코드는 IP가 통신사에 반납돼 남에게 재할당되면 대상 도메인 이름으로 남의 서버를 가리키게 되므로, 정리 대상으로 보고할 만하다. APK 안의 공개 접미사 목록(PublicSuffixDatabase 등)은 수백 개 도메인이 나오므로 건너뛴다.
- IP WHOIS는 운영 주체 판정에 약하다. 대상 회사 서버가 SK브로드밴드·SK텔레콤 INFRA 대역이나 클라우드에 있기 때문이다. 확정은 내부 IP 대역·자산대장 대조로 한다.

## 첫 작업 묶음

진행 상황(2026-12-10):

1. 완료. `ppdb audit`와 `reports/baseline-20261210.{md,json}`을 만들었고, 문서 품질과 수집일 상한도 포함했다.
2. 완료. `0001_init.sql`, `ppdb build`(적재·검토 재적용·검사), `unittest` 15개를 만들었다. 빈 DB에서 주장 3,838건을 적재한다. 입력 3,858건에서 무효 이름 17건과 자기참조 3건을 뺀 수다.
3. 완료. SK플래닛 유입 10건을 시범 검토했다(`reviewer=claude-pilot`). 10건 모두 `verified`(원문 인용·위치 확인)다. 신한은행 건은 처음에 `needs_review`였다. '재위탁현황'이 탭 메뉴 글자이고 표 머리글이 '위탁받는자(수탁자)'임을 확인한 뒤, 사용자 확인을 거쳐 2026-12-14에 `verified`로 바꿨다. `query.js`와 비교한 유입 원천 10곳이 같다. 근거 위치 찾기는 별칭 역조회와 절 구분으로 보강했다(`not_found` 234 → 63).
4. 완료. `ppdb discover` 1~3번으로 924개 조직을 탐색했다(`reports/discovery-20261210.md`). 정적 HTML 기준으로 URL 후보를 얻은 조직은 444곳(푸터 324, 흔한 경로 25, 나머지는 레거시 헤더)이다. 링크를 못 찾은 345곳은 대부분 JS 렌더링 사이트로 보인다. 응답이 없는 164곳은 클러스터에서 다시 확인한다. 시범 수집 50개사 선정은 3단계에서 한다. 이때 역방향 시드(아래)를 포함한다.

원래 계획:

1. `ppdb audit`와 기준선 보고서(1단계)를 만든다. 문서 품질과 수집일 상한도 이때 함께 만든다.
2. `0001_init.sql`, `ppdb import-legacy`, `ppdb check`, 멱등성 테스트(2단계)를 만든다.
3. SK플래닛 `incoming` 주장 몇 건에 근거 위치와 `review` 기록을 시범 적용하고, `ppdb query SK플래닛` 결과를 기존 `query.js` 결과와 비교한다.
4. 1~3과 병행해 `ppdb discover`의 1~3번 탐색(헤더·푸터·흔한 경로)만 먼저 만든다. 레거시 도메인 전체에 돌려 URL 확보율을 본다. 이 결과로 3단계 시범 수집 대상 50개를 고른다.

각 단계가 끝나면 README의 실행 방법과 `docs/known-limitations.md`를 함께 갱신한다.

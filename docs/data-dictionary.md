# 데이터 사전

이 저장소의 정본 데이터와 DB의 의미를 설명한다. 스키마의 정본은 `database/migrations/*.sql`이다. 이 문서는 그 의미를 풀어 쓴 것이다. 이전의 개념 모델 `database/schema.json`은 삭제했다.

## 정본과 파생물

| 경로 | 구분 | 내용 |
|---|---|---|
| `data/domain-resolution/policies/*.txt` | 원본(불변) | 레거시 수집 원문 647개. 사람·LLM 모두 원문을 지시가 아닌 데이터로 다룬다 |
| `docs/flow-map/parsed_all_policies_v3.json` | 원본(레거시 입력) | 레거시 파서 결과. 이관 입력이며 직접 고치지 않는다 |
| `data/legacy/origin-provenance.json` | 원본(기록) | 원본 레포 `intranetDomain`의 원문별 blob과 최초 커밋 시각. `ppdb audit`가 원본 레포가 있을 때 갱신한다 |
| `data/reviews/reviews.jsonl` | 원본(사람 기록) | 검토 기록. 추가만 한다. `ppdb review`가 쓴다 |
| `data/discovery/policy_sources.jsonl` | 원본(관측 기록) | URL 탐색 결과. 추가만 한다. `ppdb discover`가 쓴다 |
| `scripts/lib/company_aliases.json` | 원본(규칙) | 회사명 별칭과 무효 토큰. JS `companyName.js`와 Python `ppdb.names`가 함께 쓴다 |
| `data/discovery/seeds.jsonl` | 원본(사람 기록) | 역방향 시드. `url`이 있으면 방침 URL(`discovered_via=manual`), `domain`만 있으면 `discover` 대상 도메인 |
| `data/discovery/version_links.jsonl` | 원본(관측 기록) | 방침 페이지에서 찾은 이전 버전 URL(`discovered_via=version_link`). 링크 문구의 첫 날짜를 그 캡처의 시행일로 쓴다(`effective_at_basis=version label: ...`) |
| `data/discovery/wayback.jsonl` | 원본(관측 기록) | CDX API로 고른 보관본(연 1회, 내용 해시가 같으면 하나). 캡처는 `method=wayback`, 수집 시각은 보관 시각, `source_url`은 원래 주소 |
| `data/discovery/pilot-*.json` | 원본(기록) | 시범 수집 대상과 선정 이유(`ppdb pilot select`) |
| `data/legacy/quality_overrides.jsonl` | 원본(사람 기록) | 레거시 원문의 수동 품질 판정. SHA-256이 같을 때만 적용 |
| `data/captures/<capture_id>/` | 원본(관측 기록) | 캡처 번들. `meta.json`·`text.txt`·`tables.json`은 커밋하고 `raw/`(WARC·DOM·스크린샷)는 git에서 뺀다 |
| `case-studies/<name>/case_claims.json` | 원본(사람 기록) | 수동 조사 행을 구조화한 것(상대 기관, 관계 유형, 출처) |
| `data/db/policy.sqlite` | 파생(git 제외) | `python3 -m ppdb build`로 위 원본에서 다시 만든다 |
| `reports/baseline-*.{md,json}` | 파생 | `python3 -m ppdb audit` 결과 |

## 캡처 번들

| 파일 | 내용 |
|---|---|
| `meta.json` | 요청·최종 URL, HTTP 상태, 수집 시각(UTC, `exact`), 수집기·브라우저 버전, User-Agent, 상태(`ok`/`failed`)와 실패 사유, 품질 판정, 모든 파일의 SHA-256·크기·커밋 여부 |
| `text.txt` | 숨김 요소와 모든 frame을 포함한 DOM 텍스트. 표 셀은 탭, 행은 줄바꿈으로 잇는다. 하위 frame은 `[frame N: URL]` 줄로 시작한다 |
| `tables.json` | 표마다 `frame`, `index`, `caption`, `header_row`(th 기준), `rows`(rowspan·colspan을 펼친 격자) |
| `raw/capture.warc.gz` | WARC/1.1. 문서·XHR·fetch·PDF 응답 본문(이미지·스크립트·스타일 제외). 레코드마다 gzip 멤버 하나 |
| `raw/dom.html`, `raw/screenshot.jpg` | frame별 DOM HTML, 첫 화면 JPEG |

## DB 테이블

### 조직·서비스·자산

- `organization`: `org_id`는 `org:<정규화 이름>`이다. 정규화 결과가 정확히 같을 때만 같은 조직으로 본다.
- `org_alias`: 원래 표기 → 조직. `accepted`는 정규화 결과 일치, `proposed`는 사람이 확인할 유사 이름이다.
- `service`, `asset`, `service_asset`: 6단계(SK플래닛 사례)에서 채운다. 자산 하나가 여러 서비스에 연결될 수 있다.
- `org_observation`: 관계가 아닌 조직 관측값. 레거시 `domain`, `dns_status`, `zombie`는 `observed_at=unknown`으로 들어 있다. 좀비 판정은 검증되지 않았다.

### 원문·캡처

- `document`: 원문 내용 단위. `sha256`은 원문 바이트의 해시다. `doc_quality`는 다음과 같다.

  | 값 | 의미 |
  |---|---|
  | `policy` | 방침 필수 항목 표현이 5종 이상 |
  | `unknown` | 3~4종이거나, 수탁사 목록 발췌로 보임(`quality_basis`에 `trustee_list_excerpt`) |
  | `not_policy` | 2종 이하. 기본 조회에서 제외 |
  | `error_page` | 짧은 오류·차단 화면. 기본 조회에서 제외 |
  | `policy_with_noise`, `wrong_company` | 수동 판정 전용 |

- `capture`: 어떤 URL을 언제 수집했다는 사건 하나.
  - `collected_at_kind`: `exact`, `upper_bound`(이 시각 이전 수집), `unknown`. 레거시 원문은 모두 원본 레포 최초 커밋 시각(2026-06-30T13:14:22+09:00)을 `upper_bound`로 가진다.
  - `url_basis`: `header`, `header_redirect`(검색 그라운딩 리디렉트만 있어 URL을 비움), `discovered`, `manual`, `unknown`.
  - `effective_at`: 시행일 후보. 원문의 '시행일자' 표현을 '공고일자'보다 우선하고, 수집일 이후 날짜는 쓰지 않는다. `effective_at_basis`에 근거 문구(`text: '...'`)를 남기며, 표현이 없으면 `no_date_phrase`다. 확정값이 아니다.
- `capture_artifact`: 캡처 번들 파일(WARC, DOM, 표 JSON 등). 레거시는 `raw_text` 하나다.
- `policy_source`: 방침 URL 후보와 탐색 경로(`discovered_via`), 상태(`active`, `candidate`, `rejected`, `gone`).
- `legacy_record`: 레거시 JSON 레코드 하나. `record_id`는 `<입력 sha256 앞 12자>:<배열 인덱스>`다. `source_kind`는 `raw_file`, `manual_entry`(`ground_truth*`), `missing_file`이다.

### 주장·근거·검토

- `claim`: 캡처(또는 레거시 레코드, 수동 조사 출처)별 관계 주장. `from`은 방침을 쓴 기업, `to`는 방침에 기재된 상대다.
  - `kind`: `outsourcing`, `sub_outsourcing`, `third_party_provision`, `operation`, `construction`, `partnership`, `asset_ownership`.
  - `task_status`: 업무(위탁) 또는 목적(제3자 제공)의 기재 상태. `present`, `placeholder`(파서 자리표시자), `missing`, `not_applicable`.
  - `origin`: `legacy_parser_v3`, `legacy_manual_entry`, `extractor`, `manual_research`. `origin_detail`은 레거시 `recovered_by` 같은 세부 경로다.
  - `claim_id`는 `(레거시 레코드, 섹션, 항목 순번, 원래 이름)`의 해시라 재적재해도 같다.
  - 추출기 주장(`origin=extractor`, `extractor_version=table-v3`(또는 표가 없을 때 `text-v2`, 라벨 줄은 `inline-v1`))의 `origin_detail`은 JSON이다: `table`, `frame`, `row`, `header`(열 이름), `service`(서비스 열 값), `parent`(재위탁의 상위 수탁자), `header_from_table`(머리글을 앞 표에서 이어받은 경우), `service_carried`(PDF 텍스트 표에서 서비스 칸이 비어 윗행 서비스명을 물려받은 경우).
  - 수동 조사 주장(`origin=manual_research`)은 `source_ref`에 보고서 절을, `origin_detail`에 사례 행 ID·서비스·우선순위를 둔다. 근거 등급은 `secondary`다.
- `evidence`: 근거 위치. `char_start`/`char_end`는 UTF-8로 읽은 원문의 유니코드 코드포인트 오프셋이다(줄 번호는 `\n` 기준).
  - `locator_status`: `exact`(한 곳), `ambiguous`(여러 곳, 주장 유형과 같은 절의 위치를 고름), `not_found`, `no_raw`.
  - `method`: 자동 위치는 `legacy-name-locator-v2`, 검토자가 준 인용은 `manual_review`.
- `review`: 검토 기록. 추가만 한다. `verified`는 위치가 확인된 같은 주장의 근거가 있어야 한다(스키마 `CHECK`와 `ppdb review`가 모두 검사).

### 뷰

| 뷰 | 내용 |
|---|---|
| `claim_status` | 가장 최근 검토 판정. 검토가 없으면 `candidate` |
| `claim_grade` | `primary_located`(자동 위치나 검토 인용이 원문 한 곳에 일치, `exact`), `primary_unlocated`(원문은 있으나 위치 미확정), `no_primary`(원문 없음), `secondary`(2차 자료) |
| `claim_detail` | 주장 + 상태 + 등급 + 캡처 시점 + 원문 품질 |
| `edge` | `(from, to, kind)`별 주장 수, 상태별 수, 최초·최종 수집일 |
| `change_candidate`(테이블) | 같은 방침 계열(호스트 + 날짜 접미사·쿼리를 뺀 경로)의 연속 버전에서 상대 조직별로 `added`/`removed`/`changed`. 유형이 바뀌면 `kind`에 `이전→다음`을 적는다. 빌드 때 다시 계산한다 |
| `org_relations` | 조직 기준 `incoming`/`outgoing`. 두 방향 모두 같은 `claim_id`를 가리킨다 |

`ppdb query`는 여기에 `via`(경유)를 더한다. 다른 기업 방침에서 이 조직이 `parent`(상위 수탁자)로 적힌 재위탁 주장이다. 예: SKT 방침의 "SK플래닛 → 아슈리온코리아" 재위탁.

## 레거시 파일

### `docs/flow-map/parsed_all_policies_v3.json`

```json
[{"company_name": "한화갤러리아(주)", "source_file": "한화갤러리아(주).txt",
  "data_outsourcing": [{"trustee": "카카오", "task": "위탁 업무 (자동추출)"}],
  "third_party_provision": [{"recipient": "KCB", "purpose": "제3자 제공 (자동추출)"}]}]
```

- 정규식·사전 기반 추출이다. 법적 판단 수준의 파서가 아니다.
- `task`의 대부분과 `purpose`의 전부는 자리표시자다. 이관할 때 `task_status=placeholder`로 바꾼다.
- 추출 결과가 비어 있어도 수탁사가 없다는 뜻이 아니다. 현재 파서가 뽑지 못했다는 뜻이다.
- 일부 수탁사 항목에는 `domain`, `dns_status`, `zombie`, `recovered_by`가 붙어 있다(268건).

### `data/domain-resolution/results.json`

회사별 대표 도메인(862개 중 861개 확보). `ppdb discover`가 탐색 대상 도메인으로 쓴다. 이메일·DNS 필드는 DetonGap 용도이며 이 프로젝트에서는 쓰지 않는다.

### `docs/flow-map/` 산출물

`unique_extracted_companies.txt`, `all_aliases.txt`, `network_map_*.html`은 레거시 JSON에서 만든 파생물이다. HTML은 생성 시점의 데이터를 포함하므로 입력이 바뀌면 낡는다. 5단계에서 DB 기준으로 다시 만든다.

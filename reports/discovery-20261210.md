# 방침 URL 탐색 결과 (2026-12-10)

생성: `python3 -m ppdb discover --workers 12`. 원자료는 `data/discovery/policy_sources.jsonl`이다(행마다 확인 시각과 근거 메모가 있다).

정적 HTML만 확인했다. 렌더링하지 않았고, 차단(WAF·403)은 우회하지 않았다. 도메인당 요청 간격은 1초 이상이다.

## 조직 단위

| 항목 | 값 |
|---|---|
| 대상 조직 | 924 |
| 도메인이 있는 조직 | 858 |
| 레거시 헤더 URL이 있는 조직 | 248 |
| 푸터 링크로 찾음 | 324 |
| 흔한 경로로 찾음(푸터 실패 후) | 25 |
| URL 후보가 하나라도 있음(헤더 포함) | 444 |
| 응답 없음(DNS·연결 실패) | 164 |
| 응답은 있으나 링크 못 찾음 | 345 |

## 행 단위 (탐색 경로, 상태)

| 경로 | 상태 | 행 |
|---|---|---|
| footer_link | active | 340 |
| footer_link | candidate | 25 |
| footer_link | gone | 164 |
| footer_link | rejected | 346 |
| known_path | candidate | 26 |
| legacy_header | candidate | 249 |

## 실패 사유

| 사유 | 행 |
|---|---|
| HTTP 200이지만 정적 HTML에 링크 없음 | 311 |
| DNS 조회 실패 | 84 |
| 시간 초과 | 46 |
| TLS 오류 | 20 |
| HTTP 403 | 19 |
| RemoteDisconnected | 7 |
| HTTP 404 | 5 |
| URLError | 5 |
| HTTP 302 | 2 |
| ConnectionResetError | 2 |
| HTTP 503 | 2 |
| HTTP 502 | 2 |
| HTTP 500 | 2 |
| HTTP 421 | 1 |
| HTTP 400 | 1 |
| HTTP 409 | 1 |

## 해석

- "HTTP 200이지만 링크 없음"이 가장 많다. 대부분 푸터를 JS로 그리는 사이트로 보이며, 3단계 Playwright 수집 대상이다.
- DNS 실패와 시간 초과는 이 Mac의 네트워크(사내 DNS·프록시)에서 본 결과다. 폐업이나 도메인 만료의 증거가 아니다. 클러스터에서 다시 확인한다.
- `footer_link`/`candidate`는 링크가 다른 도메인(그룹 공통 방침 등)을 가리키는 경우다. 사람이 확인해야 한다.
- 레거시 헤더 URL은 응답을 확인하지 않은 후보다.

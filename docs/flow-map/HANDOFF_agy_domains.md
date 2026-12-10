# 핸드오프 — 수탁사 도메인 해석 (AGY용)

## 지금 상태

수탁사 회수→검수→도메인해석→좀비검출→parsed_v3 병합 파이프라인을 돌렸고,
**도메인 미해석 170개**만 남았다. 이것만 채우면 된다.

- 전체 고유 수탁사: **915개**
- 도메인 해석됨: **745개**
- **미해석(TODO): 170개** → `docs/flow-map/domains_TODO_for_agy.json`
- 현재까지 확정 좀비 4개: 네오메디아(neo-media.co.kr), KTB신용정보(ktbcredit.com), ㈜큐비트엑스(prowise-inc.com), 큐오피스(q-office.co.kr) — 전부 NXDOMAIN

## AGY가 할 일

`docs/flow-map/deep_extracted_trustees.domains.json` 은 `[{name, domain, source, note}]` 배열이다.
`domain: null` 인 항목 170개의 공식 도메인을 웹검색으로 채워라.

규칙:
- 도메인은 호스트만 (www·http·경로 제외, 예 `kt.com`).
- 확신 서는 공식 도메인만. 추측 금지. 못 찾으면 `null` 유지하고 `note`에 사유.
- **폐업/사업종료/합병/도메인만료 단서가 있으면 note에 반드시 적고, 등록됐던 도메인을 알면 domain에 적어라** (그게 죽었는지는 다음 단계 DNS가 판정 — 좀비 후보의 핵심).
- 동명이인은 수탁 맥락(IT/물류/마케팅/인증/콜센터/금융/의료/시스템운영)에 맞는 법인 선택.
- 채운 항목은 `source`를 `"agy"`로 바꿔라.

남은 170개는 대부분 영세 B2B·법무사·자판기(밴딩)·소형 물류/운수라 공식 홈페이지가 없을 수 있다(보고서 ⑤ 블랙박스). 그런 건 null로 두면 된다 — 도메인 없음 ≠ 좀비.

## AGY가 끝낸 뒤 마무리 (스크립트 4개, 순서대로)

```bash
cd /Users/1004276/Downloads/intranetDomain

# 1. 도메인 DNS 생사 확인 → 좀비 검출
node scripts/detect_zombie_trustees.js
#   → docs/flow-map/deep_extracted_trustees.zombies.json

# 2. table+phase2 vetted 통합
node scripts/combine_vetted.js
#   → docs/flow-map/deep_extracted_trustees.vetted.json (191사)

# 3. parsed_v3를 병합 전 백업본으로 되돌림 (멱등 보장)
cp docs/flow-map/parsed_all_policies_v3.bak.json docs/flow-map/parsed_all_policies_v3.json

# 4. vetted + zombie를 parsed_v3 data_outsourcing에 병합
node scripts/merge_trustees_to_parsed.js --apply
```

병합 엔트리 스키마: `{trustee, task, domain, zombie, dns_status, recovered_by:"deep-extract"}`.
`zombie:true` 인 항목이 DetonGap "④ 좀비 수탁사" 증거다.

## 핵심 파일

| 파일 | 내용 |
|---|---|
| `deep_extracted_trustees.domains.json` | name→domain 정본 (AGY가 채울 곳) |
| `domains_TODO_for_agy.json` | 미해석 170개 이름 목록 |
| `deep_extracted_trustees.vetted.table.json` / `.phase2.json` | 검수 완료 수탁사 (table / image·DOM) |
| `deep_extracted_trustees.zombies.json` | DNS 판정 결과 |
| `parsed_all_policies_v3.json` / `.bak.json` | 병합본 / 병합전 백업 |

## 주의 — 커버리지 한계

- image/OCR 경로는 phase2에서 0건 회수 (통짜 이미지 표가 실제로 없었거나 OCR 실패). 통짜 이미지로 숨긴 고스트가 더 있을 수 있음.
- 미해석 170개는 좀비일 수도, 그냥 도메인 없는 영세업체일 수도 있음. DNS가 NXDOMAIN을 줘야만 좀비로 단정.

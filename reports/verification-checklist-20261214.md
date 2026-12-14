# 사람이 확인할 검증 기록 (2026-12-14)

AI(`claude-pilot`)가 기록한 판정 중 사람이 확인해야 할 것만 모았다. 항목마다 **원문을 열어 인용문을 찾고, 아래 두 질문에 예/아니오로 답하면 된다.**

1. 인용문이 그 원문에 실제로 있는가?
2. 인용문이 있는 절이 '유형' 칸과 같은가? (위탁 표인지, 제3자 제공 표인지)

출처 URL이 없는 항목은 저장소의 원문 파일(마지막 열)을 연다. 원문은 2026-06-30 이전에 수집한 레거시 텍스트다. 지금 사이트 내용과 다를 수 있으므로 **현재 계약 여부는 판단 대상이 아니다.**

## A. SK플래닛 유입 주장 10건 (`verified`로 기록됨)

| # | 원천 | 유형 | 찾을 인용문 | 원문 위치 | 원문 |
|---|---|---|---|---|---|
| 1 | SK에너지 | 위탁(수탁사가 SK플래닛) | `SK플래닛㈜ ⏎ 더왕대박 행사 운영대행(사은품 구매, 배송, 신청내역/사은품 수령 안내 등)` | 435행 | https://www.skenergy.com/business/enclean/policy `data/domain-resolution/policies/SK에너지 주식회사.txt` |
| 2 | 고려대부속안산병원 | 위탁(수탁사가 SK플래닛) | `(주)SK플래닛 ⇥ 오픈카드 서비스 대행(금융정보저장 서비스) ⇥ 등록번호, 카드번호, 유효기간, 생년월일 ⇥ 위탁계약 종료시까지` | 227행 |  `data/domain-resolution/policies/고려대부속안산병원.txt` |
| 3 | 고려대학교구로병원 | 위탁(수탁사가 SK플래닛) | `(주)SK플래닛 ⇥ 오픈카드 서비스 대행(금융정보저장 서비스) ⇥ 등록번호, 카드번호, 유효기간, 생년월일 ⇥ 위탁계약 종료시까지` | 227행 |  `data/domain-resolution/policies/고려대학교구로병원.txt` |
| 4 | 고려대학교의료원 | 위탁(수탁사가 SK플래닛) | `(주)SK플래닛 ⇥ 오픈카드 서비스 대행(금융정보저장 서비스) ⇥ 등록번호, 카드번호, 유효기간, 생년월일 ⇥ 위탁계약 종료시까지` | 227행 |  `data/domain-resolution/policies/고려대학교의료원.txt` |
| 5 | 대한항공 | 위탁(수탁사가 SK플래닛) | `에스케이플래닛(주) ⇥ 상품 추천 서비스` | 330행 |  `data/domain-resolution/policies/(주)대한항공_2.txt` |
| 6 | 신한은행 | 위탁(수탁사가 SK플래닛) | `SK플래닛 ⇥ 슈퍼SOL고객 대상으로 외식업체 할인 쿠폰 제공 서비스 '맛있는 쿠폰 ' ⇥ 고객번호 ⇥ 고객플랫폼부` | 49행 | https://www.shinhan.com/hpe/index.jsp#050404010300 `data/domain-resolution/policies/신한은행.txt` |
| 7 | CJ올리브네트웍스 | 제3자 제공(SK플래닛이 받음) | `포인트 결제 ⇥ [OK캐쉬백] ⏎ SK플래닛㈜` | 133행 |  `data/domain-resolution/policies/CJ올리브네트웍스.txt` |
| 8 | SK에너지 | 제3자 제공(SK플래닛이 받음) | `SK플래닛(주) ⏎ OK캐쉬백/엔크린 보너스 카드 회원가입 여부 확인 (OK캐쉬백/엔크린 보너스 카드 비회원의 경우 회원 가입을 위한 본인 확인) OK캐쉬백 포인` | 411행 | https://www.skenergy.com/business/enclean/policy `data/domain-resolution/policies/SK에너지 주식회사.txt` |
| 9 | 에스에스지닷컴 | 제3자 제공(SK플래닛이 받음) | `SK플래닛 주식회사 ⏎ 포인트 적립 및 사용` | 478행 | https://member.ssg.com/comm/privacy/intgInfo.ssg?site=small `data/domain-resolution/policies/(주)에스에스지닷컴.txt` |
| 10 | 예스이십사 | 제3자 제공(SK플래닛이 받음) | `에스케이플래닛㈜ ⇥ OK캐쉬백 아이디, 비밀번호, OK캐쉬백 카드번호` | 254행 |  `data/domain-resolution/policies/예스이십사 주식회사.txt` |

틀린 항목이 있으면 `python3 -m ppdb review <claim_id> --decision rejected --reviewer <이름> --note '<이유>'`로 기록한다. claim_id는 `python3 -m ppdb query SK플래닛 --direction incoming`의 마지막 열이다.

## B. 정밀도·재현율 판정 (참고 수치, 선택)

- `data/eval/precision-table-v1-20261214.jsonl`: 150건 중 오답으로 판정한 15건(`correct: false`)만 보면 된다. 각 행의 `header`와 `row`를 보고 이름 칸 값이 기관이 아닌지 확인한다.
- `data/eval/recall-20261214.jsonl`: 30개 원문 중 아무거나 2~3개를 골라 `ground_truth` 목록이 원문의 수탁사·제공처를 빠짐없이 적었는지 본다. 빠진 것이 많으면 재현율 수치가 과대평가된 것이다.

## C. 판단이 필요한 원문 품질 1건

- `data/domain-resolution/policies/에스케이플래닛(주).txt`: 수탁사 목록 발췌본이다. 누가 언제 만든 발췌인지 알면 `data/legacy/quality_overrides.jsonl`의 메모를 고친다.

# SK플래닛 사례 판정 (2026-12-14)

생성: `python3 -m ppdb case-report skplanet`. 수동 조사 행마다 DB의 공개 방침 근거를 대조한 결과다.

판정 순서: `db_confirmed`(수집 원문에 관계 주장 있음) → `parsing_gap`(원문에 이름은 있으나 주장 없음) → `business_only`(원문 수집됨, 이름 없음, 구축·협력 관계) / `needs_internal_check`(원문 수집됨, 이름 없음, 처리 관계) → `collection_gap`(상대 기관 방침 미수집). 기관이 여럿이면 가장 강한 판정을 행 판정으로 쓴다. 상대 방침이 서비스별로 수탁자를 적으면(예: SKT) 서비스명이 맞는 주장이 있어야 `db_confirmed`다.

**`db_confirmed`도 현재 계약이나 운영 책임을 확정하지 않는다.** 수집 시점의 방침 기재만 뜻한다. 내부 자산대장·계약 확인은 별도로 필요하다.

| ID | 서비스 | 유형 | 판정 | 기관별 근거 |
|---|---|---|---|---|
| S01 | 행복커뮤니티 / 인공지능 돌봄 | operation | **db_confirmed** | SK텔레콤: db_confirmed (원문 2, 이름 언급 2, 주장 114, 서비스명 일치 2, 반대 방향 주장 40); 행복커넥트: needs_internal_check (원문 1, 이름 언급 0, 주장 0) |
| S02 | 해피해빗 / 에코시스템 | construction | **business_only** | 행복커넥트: business_only (원문 1, 이름 언급 0, 주장 0); SK텔레콤: business_only (원문 2, 이름 언급 2, 주장 114, 서비스명 일치 0, 반대 방향 주장 40) |
| S03 | 해피해빗 에코얼라이언스 | construction | **collection_gap** | 솔레오: collection_gap (원문 0, 이름 언급 0, 주장 0) |
| S04 | 실버프렌드 / 시니어 AI 메모리 케어 | construction | **business_only** | SK하이닉스: business_only (원문 1, 이름 언급 0, 주장 0) |
| S05 | 스마트 병실 / 동탄성심병원 | construction | **business_only** | 한림대학교의료원: business_only (원문 1, 이름 언급 0, 주장 0) |
| S06 | 대안신용평가 공동사업 | partnership | **business_only** | 크레파스솔루션: business_only (원문 1, 이름 언급 0, 주장 0) |
| S07 | 행복두끼 기부 | partnership | **business_only** | 행복나래: business_only (원문 1, 이름 언급 0, 주장 0, 반대 방향 주장 2) |
| S08 | 행복얼라이언스 서포터즈 | partnership | **business_only** | 행복나래: business_only (원문 1, 이름 언급 0, 주장 0, 반대 방향 주장 2) |
| S09 | OK캐쉬백 기부금 처리 (밀알복지재단) | outsourcing | **db_confirmed** | 밀알복지재단: db_confirmed (원문 3, 이름 언급 3, 주장 3) |
| S10 | OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) | outsourcing | **db_confirmed** | 플랜코리아: db_confirmed (원문 1, 이름 언급 1, 주장 1); 세이브더칠드런: db_confirmed (원문 1, 이름 언급 1, 주장 1) |
| S11 | 행복충전 / 행복1톤 | operation | **db_confirmed** | SK가스: db_confirmed (원문 1, 이름 언급 1, 주장 9, 반대 방향 주장 19) |
| S12 | SK플래닛 공식 웹사이트 | construction | **business_only** | 행복ICT: business_only (원문 1, 이름 언급 0, 주장 0) |
| C01 | 착한셔틀 | 후보 | **business_only** | 행복커넥트: business_only (원문 1, 이름 언급 0, 주장 0) |
| C02 | AI 안부든든 | 후보 | **business_only** | 행복커넥트: business_only (원문 1, 이름 언급 0, 주장 0); SK텔레콤: business_only (원문 2, 이름 언급 2, 주장 114, 서비스명 일치 0, 반대 방향 주장 40) |
| C03 | AI 콜 케어 / AI 콜 | 후보 | **business_only** | SK텔레콤: business_only (원문 2, 이름 언급 2, 주장 114, 서비스명 일치 0, 반대 방향 주장 40) |
| C04 | 도란도란 / 기존 실버프렌드 | 후보 | **business_only** | SK하이닉스: business_only (원문 1, 이름 언급 0, 주장 0) |
| C05 | 스마트 병실 확대 / HICU | 후보 | **business_only** | 한림대학교의료원: business_only (원문 1, 이름 언급 0, 주장 0) |
| C06 | SCM·사회적 가치 플랫폼 | 후보 | **business_only** | 행복나래: business_only (원문 1, 이름 언급 0, 주장 0, 반대 방향 주장 2) |
| C07 | T-together / GiveU / WithU | 후보 | **business_only** | 행복ICT: business_only (원문 1, 이름 언급 0, 주장 0) |
| C08 | 포용적 금융 플랫폼 / 청년5.5 | 후보 | **business_only** | 행복나눔재단: business_only (원문 1, 이름 언급 0, 주장 0); 크레파스솔루션: business_only (원문 1, 이름 언급 0, 주장 0) |
| C09 | 행복그린넷·장애인표준사업장 IT 서비스 | 후보 | **collection_gap** | 행복그린넷: collection_gap (원문 0, 이름 언급 0, 주장 0) |
| C10 | 기타 NGO 기부 연계(굿네이버스 등) | 후보 | **business_only** | 굿네이버스: business_only (원문 1, 이름 언급 0, 주장 0) |

## 서비스와 자산

같은 자산을 여러 사례 행이 가리키면 별개 시스템이 아니라 같은 시스템의 다른 사업일 수 있다. 자산은 보고서에 적힌 공개 식별자만 넣었다.

- 공유 자산 `other:OK캐쉬백 앱 내 기부·포인트 결제 기능`(개발·운영 SK플래닛): S07, S09, S10
- S01: web_url:https://www.aicare.biz
- S02: domain:www.happyhabit.co.kr, other:onestore:0000752260
- S07: other:OK캐쉬백 앱 내 기부·포인트 결제 기능, web_url:https://www.happyalliance.org/donation
- S08: other:Syrup Wallet 앱 멤버십 카드(과거)
- S09: other:OK캐쉬백 앱 내 기부·포인트 결제 기능
- S10: other:OK캐쉬백 앱 내 기부·포인트 결제 기능
- S11: android_package:com.skgas.membership, domain:www.happylpg.com, ios_app_id:6468985852
- S12: domain:www.skplanet.com
- C01: android_package:kr.co.happyconnect.goodshuttle
- C06: domain:www.socialvalueconnect.com, domain:www.speedmall.co.kr

## 근거 예시

- S01 SK텔레콤: outsourcing — 서비스에 필요한 서버 운용 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_5d3c6fa6fc7c4b94`)
- S01 SK텔레콤: outsourcing — 서비스에 필요한 서버 운용 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=91, 수집 2026-12-13T22:46:42+00:00, `clm_7608d4ff5b604b60`)
- S02 SK텔레콤: outsourcing — 개인정보 이용, 처리 위탁 및 정보∙광고 수신 동의 고객에 대한 SK텔레콤과 제휴사의 상품∙서비스 광고/홍보/프로모션/이벤트 제공 활동 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_7d6ca405c55f4af3`)
- S02 SK텔레콤: outsourcing — 이동전화 서비스 또는 IoT 부가서비스 관련 고객 의견 응대 처리 및 통화 부가서비스(VAS)류, 문자메시지(SMS)류, 스팸차단류, 소리샘류, 컬러링류 등 서비스의 운영 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_2cb0d8df3624cf12`)
- S02 SK텔레콤: outsourcing — 문자매니저 서비스 운영, 인프라 유지 보수 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_591a3de22ba21ebd`)
- S09 밀알복지재단: outsourcing — OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행 및 전달 (https://www.miral.org/etc/privacy_250331.do, 수집 2026-12-13T22:46:49+00:00, `clm_22abba2b10ac2283`)
- S09 밀알복지재단: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.miral.org/etc/privacy_230529.do, 수집 2026-12-13T22:46:46+00:00, `clm_ba6074c73da85f56`)
- S09 밀알복지재단: outsourcing — OK캐쉬백 포인트로 결제한 기부금의 세제혜택을 위하여 국세청 전자기부금영수증 등록 및 기부금영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행 및 전달 (https://www.miral.org/etc/privacy.do, 수집 2026-12-13T22:46:44+00:00, `clm_61f0673cfa4d696f`)
- S10 플랜코리아: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.plankorea.or.kr/additional/privacy-policy/, 수집 2026-12-13T22:46:56+00:00, `clm_efd7c8109dbf70db`)
- S10 세이브더칠드런: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1, 수집 2026-12-13T22:46:51+00:00, `clm_9e1ee1bbfef0dcd5`)
- S11 SK가스: third_party_provision — · OK 캐쉬백 서비스 가입 및 서비스 제공 · OK 캐쉬백 제휴 가맹점과의 각종 포인트 정산 · OK 캐쉬백 서비스 제공 관련 고지사항 전달, 본인의사 확인, 서비스 관련 상담, 불만 처리 등 원활한 의사소통 경로 (https://www.happylpg.com/etc/privacy.aspx, 수집 2026-12-13T22:46:39+00:00, `clm_1f8f6e0f2edcd5e0`)
- S11 SK가스: outsourcing — · 모바일 어플리케이션 및 고객 DB운영 · 프로모션 및 이벤트 기획/운영 (https://www.happylpg.com/etc/privacy.aspx, 수집 2026-12-13T22:46:39+00:00, `clm_50eb168cde4e1c7f`)
- S11 SK가스: outsourcing — · 모바일 어플리케이션 및 고객 DB운영 · 프로모션 및 이벤트 기획/운영 (https://www.happylpg.com/etc/privacy.aspx, 수집 2026-12-13T22:46:39+00:00, `clm_3b24f462cd2f2b9e`)
- C02 SK텔레콤: outsourcing — 개인정보 이용, 처리 위탁 및 정보∙광고 수신 동의 고객에 대한 SK텔레콤과 제휴사의 상품∙서비스 광고/홍보/프로모션/이벤트 제공 활동 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_7d6ca405c55f4af3`)
- C02 SK텔레콤: outsourcing — 이동전화 서비스 또는 IoT 부가서비스 관련 고객 의견 응대 처리 및 통화 부가서비스(VAS)류, 문자메시지(SMS)류, 스팸차단류, 소리샘류, 컬러링류 등 서비스의 운영 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_2cb0d8df3624cf12`)
- C02 SK텔레콤: outsourcing — 문자매니저 서비스 운영, 인프라 유지 보수 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_591a3de22ba21ebd`)
- C03 SK텔레콤: outsourcing — 개인정보 이용, 처리 위탁 및 정보∙광고 수신 동의 고객에 대한 SK텔레콤과 제휴사의 상품∙서비스 광고/홍보/프로모션/이벤트 제공 활동 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_7d6ca405c55f4af3`)
- C03 SK텔레콤: outsourcing — 이동전화 서비스 또는 IoT 부가서비스 관련 고객 의견 응대 처리 및 통화 부가서비스(VAS)류, 문자메시지(SMS)류, 스팸차단류, 소리샘류, 컬러링류 등 서비스의 운영 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_2cb0d8df3624cf12`)
- C03 SK텔레콤: outsourcing — 문자매니저 서비스 운영, 인프라 유지 보수 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy, 수집 2026-12-13T22:46:40+00:00, `clm_591a3de22ba21ebd`)

## 요약

`db_confirmed` 4, `parsing_gap` 0, `business_only` 16, `needs_internal_check` 0, `collection_gap` 2

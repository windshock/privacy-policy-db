# SK플래닛 사례 판정 (2026-12-14)

생성: `python3 -m ppdb case-report skplanet`. 수동 조사 행마다 DB의 공개 방침 근거를 대조한 결과다.

판정 순서: `db_confirmed`(수집 원문에 관계 주장 있음) → `parsing_gap`(원문에 이름은 있으나 주장 없음) → `business_only`(원문 수집됨, 이름 없음, 구축·협력 관계) / `needs_internal_check`(원문 수집됨, 이름 없음, 처리 관계) → `collection_gap`(상대 기관 방침 미수집). 기관이 여럿이면 가장 강한 판정을 행 판정으로 쓴다. 상대 방침이 서비스별로 수탁자를 적으면(예: SKT) 서비스명이 맞는 주장이 있어야 `db_confirmed`다.

**`db_confirmed`도 현재 계약이나 운영 책임을 확정하지 않는다.** 수집 시점의 방침 기재만 뜻한다. 내부 자산대장·계약 확인은 별도로 필요하다.

| ID | 서비스 | 유형 | 판정 | 기관별 근거 |
|---|---|---|---|---|
| S01 | 행복커뮤니티 / 인공지능 돌봄 | operation | **db_confirmed** | SK텔레콤: db_confirmed (원문 259, 이름 언급 163, 주장 3273, 서비스명 일치 88, 반대 방향 주장 99); 행복커넥트: needs_internal_check (원문 3, 이름 언급 0, 주장 0) |
| S02 | 해피해빗 / 에코시스템 | construction | **business_only** | 행복커넥트: business_only (원문 3, 이름 언급 0, 주장 0); SK텔레콤: business_only (원문 259, 이름 언급 163, 주장 3273, 서비스명 일치 0, 반대 방향 주장 99) |
| S03 | 해피해빗 에코얼라이언스 | construction | **collection_gap** | 솔레오: collection_gap (원문 0, 이름 언급 0, 주장 0) |
| S04 | 실버프렌드 / 시니어 AI 메모리 케어 | construction | **business_only** | SK하이닉스: business_only (원문 1, 이름 언급 0, 주장 0) |
| S05 | 스마트 병실 / 동탄성심병원 | construction | **business_only** | 한림대학교의료원: business_only (원문 2, 이름 언급 0, 주장 0) |
| S06 | 대안신용평가 공동사업 | partnership | **business_only** | 크레파스솔루션: business_only (원문 1, 이름 언급 0, 주장 0) |
| S07 | 행복두끼 기부 | partnership | **business_only** | 행복나래: business_only (원문 13, 이름 언급 0, 주장 0, 반대 방향 주장 5) |
| S08 | 행복얼라이언스 서포터즈 | partnership | **business_only** | 행복나래: business_only (원문 13, 이름 언급 0, 주장 0, 반대 방향 주장 5) |
| S09 | OK캐쉬백 기부금 처리 (밀알복지재단) | outsourcing | **db_confirmed** | 밀알복지재단: db_confirmed (원문 13, 이름 언급 13, 주장 16) |
| S10 | OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) | outsourcing | **db_confirmed** | 플랜코리아: db_confirmed (원문 1, 이름 언급 1, 주장 2); 세이브더칠드런: db_confirmed (원문 13, 이름 언급 2, 주장 6) |
| S11 | 행복충전 / 행복1톤 | operation | **db_confirmed** | SK가스: db_confirmed (원문 5, 이름 언급 5, 주장 34, 반대 방향 주장 49) |
| S12 | SK플래닛 공식 웹사이트 | construction | **business_only** | 행복ICT: business_only (원문 1, 이름 언급 0, 주장 0) |
| C01 | 착한셔틀 | 후보 | **business_only** | 행복커넥트: business_only (원문 3, 이름 언급 0, 주장 0) |
| C02 | AI 안부든든 | 후보 | **business_only** | 행복커넥트: business_only (원문 3, 이름 언급 0, 주장 0); SK텔레콤: business_only (원문 259, 이름 언급 163, 주장 3273, 서비스명 일치 0, 반대 방향 주장 99) |
| C03 | AI 콜 케어 / AI 콜 | 후보 | **business_only** | SK텔레콤: business_only (원문 259, 이름 언급 163, 주장 3273, 서비스명 일치 0, 반대 방향 주장 99) |
| C04 | 도란도란 / 기존 실버프렌드 | 후보 | **business_only** | SK하이닉스: business_only (원문 1, 이름 언급 0, 주장 0) |
| C05 | 스마트 병실 확대 / HICU | 후보 | **business_only** | 한림대학교의료원: business_only (원문 2, 이름 언급 0, 주장 0) |
| C06 | SCM·사회적 가치 플랫폼 | 후보 | **business_only** | 행복나래: business_only (원문 13, 이름 언급 0, 주장 0, 반대 방향 주장 5) |
| C07 | T-together / GiveU / WithU | 후보 | **business_only** | 행복ICT: business_only (원문 1, 이름 언급 0, 주장 0) |
| C08 | 포용적 금융 플랫폼 / 청년5.5 | 후보 | **business_only** | 행복나눔재단: business_only (원문 2, 이름 언급 0, 주장 0); 크레파스솔루션: business_only (원문 1, 이름 언급 0, 주장 0) |
| C09 | 행복그린넷·장애인표준사업장 IT 서비스 | 후보 | **collection_gap** | 행복그린넷: collection_gap (원문 0, 이름 언급 0, 주장 0) |
| C10 | 기타 NGO 기부 연계(굿네이버스 등) | 후보 | **business_only** | 굿네이버스: business_only (원문 2, 이름 언급 0, 주장 0) |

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

- S01 SK텔레콤: outsourcing — 서비스에 필요한 서버 운용 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107, 수집 2026-12-14T01:01:40+00:00, `clm_4dc69d5196905610`)
- S01 SK텔레콤: outsourcing — 서비스에 필요한 서버운용 (https://privacy.sktelecom.com/resources/download/20210218/Attachment_4.Consignment_of_personal_information_processing_duties.pdf, 수집 2026-12-14T05:16:22+00:00, `clm_c3b163186da9f603`)
- S01 SK텔레콤: outsourcing — 서비스에 필요한 서버 운용 (https://privacy.sktelecom.com/resources/download/20230726/Attachment_4.Consignment_of_personal_information_processing_duties.pdf, 수집 2026-12-14T05:18:32+00:00, `clm_e75ec1d7993afeaa`)
- S02 SK텔레콤: outsourcing — 가입자 모집 및 관리 (https://privacy.sktelecom.com/resources/download/20231025/Attachment_4.Consignment_of_personal_information_processing_duties.pdf, 수집 2026-12-14T05:18:45+00:00, `clm_5dc726af7a870e22`)
- S02 SK텔레콤: outsourcing — 개인정보 이용, 처리 위탁 및 정보∙광고 수신 동의 고객에 대한 SK텔레콤과 제휴사의 상품∙서비스 광고/홍보/프로모션/이벤트 제공 활동 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107, 수집 2026-12-14T01:01:40+00:00, `clm_56aa4285cc64f5bc`)
- S02 SK텔레콤: outsourcing — 이동전화 서비스 또는 IoT 부가서비스 관련 고객 의견 응대 처리 및 통화 부가서비스(VAS)류, 문자메시지(SMS)류, 스팸차단류, 소리샘류, 컬러링류 등 서비스의 운영 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107, 수집 2026-12-14T01:01:40+00:00, `clm_23a3834a3199f17d`)
- S09 밀알복지재단: outsourcing — OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행 및 전달 (https://www.miral.org/etc/privacy_250331.do, 수집 2026-12-13T22:46:49+00:00, `clm_c85769eca541ddad`)
- S09 밀알복지재단: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (https://www.miral.org/etc/privacy_190717.do, 수집 2026-12-14T01:02:01+00:00, `clm_31d781a72a031804`)
- S09 밀알복지재단: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (https://www.miral.org/etc/privacy_181206.do, 수집 2026-12-14T01:01:56+00:00, `clm_e69ad8ca28be1fc7`)
- S10 플랜코리아: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.plankorea.or.kr/additional/privacy-policy/, 수집 2026-12-13T22:46:56+00:00, `clm_83e417c9f5d1e4dc`)
- S10 플랜코리아: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.plankorea.or.kr/additional/privacy-policy/, 수집 2026-12-14T03:23:41+00:00, `clm_c417b9c14c00e5e2`)
- S10 세이브더칠드런: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=604&CATEGORY_NO=2&INDEX=11&FLAG=use, 수집 2026-12-14T01:02:17+00:00, `clm_4da48327ac7875e8`)
- S10 세이브더칠드런: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1, 수집 2026-12-13T22:46:51+00:00, `clm_b29b961fe1217617`)
- S10 세이브더칠드런: outsourcing — OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및 전달 (https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1, 수집 2026-12-14T03:06:34+00:00, `clm_a4d58b79155f3ab1`)
- S11 SK가스: outsourcing — 모바일 어플리케이션 및 고객 DB운영, 프로모션 및 이벤트 기획/운영 (https://www.happylpg.com/etc/privacy.aspx, 수집 2023-09-24T00:17:09+00:00, `clm_990d9df4659a5a5b`)
- S11 SK가스: third_party_provision — 맞춤형 고객 혜택(맞춤형 정보, 쿠폰 등 제공) (https://www.happylpg.com/etc/privacy.aspx, 수집 2021-01-17T02:08:37+00:00, `clm_836c049d83bdc1a8`)
- S11 SK가스: outsourcing — 모바일 어플리케이션 및 고객 DB운영, 프로모션 및 이벤트 기획/운영 (https://www.happylpg.com/etc/privacy.aspx, 수집 2021-01-17T02:08:37+00:00, `clm_a42d2389571dfc63`)
- C02 SK텔레콤: outsourcing — 가입자 모집 및 관리 (https://privacy.sktelecom.com/resources/download/20231025/Attachment_4.Consignment_of_personal_information_processing_duties.pdf, 수집 2026-12-14T05:18:45+00:00, `clm_5dc726af7a870e22`)
- C02 SK텔레콤: outsourcing — 개인정보 이용, 처리 위탁 및 정보∙광고 수신 동의 고객에 대한 SK텔레콤과 제휴사의 상품∙서비스 광고/홍보/프로모션/이벤트 제공 활동 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107, 수집 2026-12-14T01:01:40+00:00, `clm_56aa4285cc64f5bc`)
- C02 SK텔레콤: outsourcing — 이동전화 서비스 또는 IoT 부가서비스 관련 고객 의견 응대 처리 및 통화 부가서비스(VAS)류, 문자메시지(SMS)류, 스팸차단류, 소리샘류, 컬러링류 등 서비스의 운영 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107, 수집 2026-12-14T01:01:40+00:00, `clm_23a3834a3199f17d`)
- C03 SK텔레콤: outsourcing — 가입자 모집 및 관리 (https://privacy.sktelecom.com/resources/download/20231025/Attachment_4.Consignment_of_personal_information_processing_duties.pdf, 수집 2026-12-14T05:18:45+00:00, `clm_5dc726af7a870e22`)
- C03 SK텔레콤: outsourcing — 개인정보 이용, 처리 위탁 및 정보∙광고 수신 동의 고객에 대한 SK텔레콤과 제휴사의 상품∙서비스 광고/홍보/프로모션/이벤트 제공 활동 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107, 수집 2026-12-14T01:01:40+00:00, `clm_56aa4285cc64f5bc`)
- C03 SK텔레콤: outsourcing — 이동전화 서비스 또는 IoT 부가서비스 관련 고객 의견 응대 처리 및 통화 부가서비스(VAS)류, 문자메시지(SMS)류, 스팸차단류, 소리샘류, 컬러링류 등 서비스의 운영 (https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107, 수집 2026-12-14T01:01:40+00:00, `clm_23a3834a3199f17d`)

## 요약

`db_confirmed` 4, `parsing_gap` 0, `business_only` 16, `needs_internal_check` 0, `collection_gap` 2

# SK플래닛 처리 관계 사례의 원문·시점 검증과 내부 확인 항목 (2026-12-14)

생성: `python3 -m ppdb case-timeline skplanet`. 위탁·운영처럼 개인정보 처리가 걸린 사례 행마다, 상대 기관이 공개한 방침의 모든 수집 버전에서 SK플래닛 기재를 시행일 순으로 확인했다.

- 버전은 방침 문서의 내용 해시 하나다. 같은 내용을 여러 번 수집했으면 한 줄로 묶었다.
- 시행일이 없는 버전은 최초 수집일로 정렬했다.
- 서비스별로 수탁자를 적는 방침은 사례 서비스명이 맞는 주장만 셌다.
- 방침 기재는 그 시점에 공개된 사실일 뿐이다. 계약·운영 책임은 내부 확인 항목으로 남겼다.

## 요약

| ID | 서비스 | 상대 기관 | 시행일 있는 버전 | 첫 기재 | 마지막 기재 | 최신 버전 기재 |
|---|---|---|---|---|---|---|
| S01 | 행복커뮤니티 / 인공지능 돌봄 | SK텔레콤 | 15/15 | 2025-09-24 | 2026-11-25 | 예 |
| S01 | 행복커뮤니티 / 인공지능 돌봄 | 행복커넥트 | 1/1 | - | - | **아니오** |
| S09 | OK캐쉬백 기부금 처리 (밀알복지재단) | 밀알복지재단 | 13/13 | 2018-06-11 | 2026-12-01 | 예 |
| S10 | OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) | 플랜코리아 | 0/1 | 2026-12-13 | 2026-12-13 | 예 |
| S10 | OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) | 세이브더칠드런 | 13/13 | 2018-12-22 | 2023-03-20 | **아니오** |
| S11 | 행복충전 / 행복1톤 | SK가스 | 0/1 | 2026-12-13 | 2026-12-13 | 예 |

## 버전별 기록

### S01 행복커뮤니티 / 인공지능 돌봄 (operation: 서버 운영)

**SK텔레콤**

| 시행일 | 최초 수집 | 수집 방법 | SK플래닛 이름 | 맞는 주장 | URL |
|---|---|---|---|---|---|
| 2025-09-24 | 2026-12-13 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_cf3056d92b7e8024`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=91 |
| 2025-09-24 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_b332b37455f6d52b`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=91 |
| 2026-02-25 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_b5aab8313bbf42b4`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=97 |
| 2026-03-25 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_06f0c45082799bbe`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=98 |
| 2026-04-29 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_3ba10c766e810f3e`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=99 |
| 2026-05-27 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_0fc1fa9d49fe2031`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=100 |
| 2026-06-24 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_8490bff833a14a32`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=101 |
| 2026-07-01 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_b8be9e85a62d9b28`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=102 |
| 2026-07-29 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_a4ba6f83b3d6c6e9`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=103 |
| 2026-08-19 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_94b663441654c926`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=104 |
| 2026-09-02 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_f9abe36396cbdc1f`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=105 |
| 2026-09-30 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_f110d9af549f4936`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=106 |
| 2026-10-28 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_4dc69d5196905610`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107 |
| 2026-11-25 | 2026-12-13 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_c1ce10cfad79d451`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy |
| 2026-11-25 | 2026-12-14 | playwright | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_2be76b7373114542`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy |

- 수집한 가장 이른 버전부터 기재돼 있다. 실제 시작은 더 이를 수 있다

**행복커넥트**

| 시행일 | 최초 수집 | 수집 방법 | SK플래닛 이름 | 맞는 주장 | URL |
|---|---|---|---|---|---|
| 2017-11-10 | 2026-12-13 | playwright | 없음 | - | http://happyconnect.co.kr/html/sub5_1.php |

### S09 OK캐쉬백 기부금 처리 (밀알복지재단) (outsourcing: 기부금영수증 관련 개인정보 수집·전달)

**밀알복지재단**

| 시행일 | 최초 수집 | 수집 방법 | SK플래닛 이름 | 맞는 주장 | URL |
|---|---|---|---|---|---|
| 2018-06-11 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_230cbc883bd028e2`) | https://www.miral.org/etc/privacy_180611.do |
| 2018-12-06 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_e69ad8ca28be1fc7`) | https://www.miral.org/etc/privacy_181206.do |
| 2019-03-11 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_d6971dcd864e978e`) | https://www.miral.org/etc/privacy_190311.do |
| 2019-07-17 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_31d781a72a031804`) | https://www.miral.org/etc/privacy_190717.do |
| 2021-08-18 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액)수집대행 및 전달 (`clm_e269f0b8f41aebe4`) | https://www.miral.org/etc/privacy_210818.do |
| 2022-10-06 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액)수집대행 및 전달 (`clm_6728bf63aa205175`) | https://www.miral.org/etc/privacy_221006.do |
| 2023-05-29 | 2026-12-13 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_1f5cd7a83f45a93b`) | https://www.miral.org/etc/privacy_230529.do |
| 2023-10-04 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_d840aa9b8414bc57`) | https://www.miral.org/etc/privacy_231004.do |
| 2024-06-19 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_6cb1d52c1ae4b8ea`) | https://www.miral.org/etc/privacy_240619.do |
| 2025-03-31 | 2026-12-13 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행  (`clm_c85769eca541ddad`) | https://www.miral.org/etc/privacy_250331.do |
| 2025-07-29 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행  (`clm_7000fac20e97c02d`) | https://www.miral.org/etc/privacy_250729.do |
| 2026-09-03 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금의 세제혜택을 위하여 국세청 전자기부금영수증 등록 및 기부금영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행 및 전달 (`clm_dd7d8a8fb85517aa`) | https://www.miral.org/etc/privacy_260903.do |
| 2026-12-01 | 2026-12-13 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금의 세제혜택을 위하여 국세청 전자기부금영수증 등록 및 기부금영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행 및 전달 (`clm_753daf8e14958081`) | https://www.miral.org/etc/privacy.do |

- 수집한 가장 이른 버전부터 기재돼 있다. 실제 시작은 더 이를 수 있다

### S10 OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) (outsourcing: 기부금 관련 개인정보 수집·전달)

**플랜코리아**

| 시행일 | 최초 수집 | 수집 방법 | SK플래닛 이름 | 맞는 주장 | URL |
|---|---|---|---|---|---|
| 미상 | 2026-12-13 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_83e417c9f5d1e4dc`) | https://www.plankorea.or.kr/additional/privacy-policy/ |

**세이브더칠드런**

| 시행일 | 최초 수집 | 수집 방법 | SK플래닛 이름 | 맞는 주장 | URL |
|---|---|---|---|---|---|
| 2018-12-22 | 2026-12-13 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_b29b961fe1217617`) | https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1 |
| 2023-03-20 | 2026-12-14 | playwright | 있음 | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_4da48327ac7875e8`) | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=604&CATEGORY_NO=2&INDEX=11&FLAG=use |
| 2023-05-17 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=624&CATEGORY_NO=2&INDEX=10&FLAG=use |
| 2023-07-27 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=664&CATEGORY_NO=2&INDEX=9&FLAG=use |
| 2023-11-03 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=684&CATEGORY_NO=2&INDEX=8&FLAG=use |
| 2024-05-30 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=724&CATEGORY_NO=2&INDEX=7&FLAG=use |
| 2024-09-10 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=744&CATEGORY_NO=2&INDEX=6&FLAG=use |
| 2025-02-13 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=764&CATEGORY_NO=2&INDEX=5&FLAG=use |
| 2025-03-11 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=784&CATEGORY_NO=2&INDEX=4&FLAG=use |
| 2025-11-25 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=824&CATEGORY_NO=2&INDEX=3&FLAG=use |
| 2026-07-23 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=844&CATEGORY_NO=2&INDEX=2&FLAG=use |
| 2026-09-08 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=864&CATEGORY_NO=2&INDEX=1&FLAG=use |
| 2026-11-03 | 2026-12-14 | playwright | 없음 | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=884&CATEGORY_NO=2&INDEX=0&FLAG=use |

- 수집한 가장 이른 버전부터 기재돼 있다. 실제 시작은 더 이를 수 있다

### S11 행복충전 / 행복1톤 (operation: 앱 및 고객 DB 운영, 프로모션·이벤트 운영)

**SK가스**

| 시행일 | 최초 수집 | 수집 방법 | SK플래닛 이름 | 맞는 주장 | URL |
|---|---|---|---|---|---|
| 미상 | 2026-12-13 | playwright | 있음 | third_party_provision: · OK 캐쉬백 서비스 가입 및 서비스 제공 · OK 캐쉬백 제휴 가맹점과의 각종 포인트 정산 · OK 캐쉬백 서비스 제공 관련 고지사항 전달, 본인의사 확인, 서비스 관련 상담, (`clm_a210fc285cc4c2dd`); outsourcing: · 모바일 어플리케이션 및 고객 DB운영 · 프로모션 및 이벤트 기획/운영 (`clm_fd6899d2637ea208`) | https://www.happylpg.com/etc/privacy.aspx |

## 내부 확인 항목

공개 방침으로 확인할 수 없는 항목이다. 사례 판정은 바꾸지 않았다. 내부 자료(계약서, 자산대장, 개인정보 처리 시스템 목록)로 확인한다.

- **S01 행복커뮤니티 / 인공지능 돌봄** (`db_confirmed`)
  - 현재 유효한 위탁·운영 계약서와 계약 기간
  - SK플래닛이 맡은 시스템·데이터 범위와 개인정보 처리 항목, 보관 위치
  - 내부 자산대장·개인정보 처리 시스템 목록 등록 여부
  - 위탁자의 수탁자 교육·점검 기록, 재위탁 여부
  - SK텔레콤: 수집한 가장 이른 버전(2025-09-24)부터 기재됨. 실제 시작 시점은 계약서로 확인
  - 행복커넥트: 방침에 SK플래닛 기재 없음. 이 기관과의 직접 계약이 있는지
- **S02 해피해빗 / 에코시스템** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **S03 해피해빗 에코얼라이언스** (`collection_gap`)
  - 상대 방침 미확보(솔레오). 방침 URL 또는 계약 관계를 내부 자료로 확인
- **S04 실버프렌드 / 시니어 AI 메모리 케어** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **S05 스마트 병실 / 동탄성심병원** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **S06 대안신용평가 공동사업** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **S07 행복두끼 기부** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **S08 행복얼라이언스 서포터즈** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **S09 OK캐쉬백 기부금 처리 (밀알복지재단)** (`db_confirmed`)
  - 현재 유효한 위탁·운영 계약서와 계약 기간
  - SK플래닛이 맡은 시스템·데이터 범위와 개인정보 처리 항목, 보관 위치
  - 내부 자산대장·개인정보 처리 시스템 목록 등록 여부
  - 위탁자의 수탁자 교육·점검 기록, 재위탁 여부
  - 밀알복지재단: 수집한 가장 이른 버전(2018-06-11)부터 기재됨. 실제 시작 시점은 계약서로 확인
- **S10 OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런)** (`db_confirmed`)
  - 현재 유효한 위탁·운영 계약서와 계약 기간
  - SK플래닛이 맡은 시스템·데이터 범위와 개인정보 처리 항목, 보관 위치
  - 내부 자산대장·개인정보 처리 시스템 목록 등록 여부
  - 위탁자의 수탁자 교육·점검 기록, 재위탁 여부
  - 세이브더칠드런: 현재 방침에서 빠짐(마지막 기재 2023-03-20). 관계 종료 시점과 보유 개인정보의 반환·파기 기록
  - 플랜코리아: 시행일이 표시된 과거 버전이 없어 시작 시점을 공개 자료로 알 수 없음
  - 세이브더칠드런: 수집한 가장 이른 버전(2018-12-22)부터 기재됨. 실제 시작 시점은 계약서로 확인
- **S11 행복충전 / 행복1톤** (`db_confirmed`)
  - 현재 유효한 위탁·운영 계약서와 계약 기간
  - SK플래닛이 맡은 시스템·데이터 범위와 개인정보 처리 항목, 보관 위치
  - 내부 자산대장·개인정보 처리 시스템 목록 등록 여부
  - 위탁자의 수탁자 교육·점검 기록, 재위탁 여부
  - SK가스: 시행일이 표시된 과거 버전이 없어 시작 시점을 공개 자료로 알 수 없음
- **S12 SK플래닛 공식 웹사이트** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C01 착한셔틀** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C02 AI 안부든든** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C03 AI 콜 케어 / AI 콜** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C04 도란도란 / 기존 실버프렌드** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C05 스마트 병실 확대 / HICU** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C06 SCM·사회적 가치 플랫폼** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C07 T-together / GiveU / WithU** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C08 포용적 금융 플랫폼 / 청년5.5** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지
- **C09 행복그린넷·장애인표준사업장 IT 서비스** (`collection_gap`)
  - 상대 방침 미확보(행복그린넷). 방침 URL 또는 계약 관계를 내부 자료로 확인
- **C10 기타 NGO 기부 연계(굿네이버스 등)** (`business_only`)
  - 구축 이후 운영·유지보수 계약이 남아 있는지
  - SK플래닛 인력·시스템이 상대 기관 이용자 개인정보에 접근하는지. 접근한다면 상대 방침에 위탁 기재가 없는 것이 맞는지

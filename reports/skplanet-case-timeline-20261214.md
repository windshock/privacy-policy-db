# SK플래닛 처리 관계 사례의 원문·시점 검증과 내부 확인 항목 (2026-12-14)

생성: `python3 -m ppdb case-timeline skplanet`. 위탁·운영처럼 개인정보 처리가 걸린 사례 행마다, 상대 기관이 공개한 방침의 모든 수집 버전에서 SK플래닛 기재를 시행일 순으로 확인했다.

- 버전은 방침 문서의 내용 해시 하나다. 같은 내용을 여러 번 수집했으면 한 줄로 묶었다.
- 시행일이 없는 버전은 최초 수집일로 정렬했다.
- 서비스별로 수탁자를 적는 방침은 사례 서비스명이 맞는 주장만 셌다.
- '서비스명 윗행 승계'는 PDF 표에서 서비스 칸이 비어 윗행 서비스명을 물려받은 주장이다. 원문 PDF로 한 번 더 확인한다.
- '목록 날짜'는 첨부 파일 경로의 날짜다. 옛 SK텔레콤 버전 페이지는 시행일보다 늦은 날짜의 첨부를 연결하므로, 첫·마지막 기재는 이 날짜로 셌다.
- '원문 근접'은 서비스명이 나온 줄부터 8줄 안에 SK플래닛 이름이 있는지다. 주장이 없을 때 쓰는 보조 근거라 원문으로 확인한다.
- '관계 목록'은 그 버전(첨부 포함)에서 위탁·제공 주장이 하나라도 나왔는지다. 없으면 목록이 팝업·별도 페이지에 있어 판단할 수 없다.
- 방침 기재는 그 시점에 공개된 사실일 뿐이다. 계약·운영 책임은 내부 확인 항목으로 남겼다.

## 요약

| ID | 서비스 | 상대 기관 | 시행일 있는 버전 | 첫 기재 | 마지막 기재 | 최신 버전 기재 |
|---|---|---|---|---|---|---|
| S01 | 행복커뮤니티 / 인공지능 돌봄 | SK텔레콤 | 105/105 | 2019-10-17 | 2026-11-25 | 예 |
| S01 | 행복커뮤니티 / 인공지능 돌봄 | 행복커넥트 | 3/3 | - | - | **아니오** |
| S09 | OK캐쉬백 기부금 처리 (밀알복지재단) | 밀알복지재단 | 13/13 | 2018-06-11 | 2026-12-01 | 예 |
| S10 | OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) | 플랜코리아 | 0/1 | 2026-12-13 | 2026-12-13 | 예 |
| S10 | OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) | 세이브더칠드런 | 13/13 | 2018-12-22 | 2026-11-03 | 예 |
| S11 | 행복충전 / 행복1톤 | SK가스 | 3/5 | 2020-01-30 | 2026-08-15 | 예 |

## 버전별 기록

### S01 행복커뮤니티 / 인공지능 돌봄 (operation: 서버 운영)

**SK텔레콤**

| 시행일 | 목록 날짜 | 최초 수집 | 수집 방법 | 관계 목록 | SK플래닛 이름 | 원문 근접 | 맞는 주장 | URL |
|---|---|---|---|---|---|---|---|---|
| 2018-09-01 | 2018-10-04 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=5 |
| 2018-10-05 | 2018-10-11 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=6 |
| 2018-10-12 | 2018-10-25 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=7 |
| 2018-10-26 | 2018-11-22 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=8 |
| 2018-11-23 | 2018-12-13 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=9 |
| 2018-12-14 | 2019-01-29 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=10 |
| 2019-01-30 | 2019-02-21 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=11 |
| 2019-02-22 | 2019-03-27 | 2026-12-14 | playwright | **없음** (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=12 |
| 2019-03-28 | 2019-05-01 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=13 |
| 2019-05-02 | 2019-06-24 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=14 |
| 2019-06-25 | 2019-08-28 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | - | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=15 |
| 2019-08-29 | 2019-10-17 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_abfc09467876df50`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=16 |
| 2019-12-05 | 2020-01-09 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_92eae5496ea6cf04`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=18 |
| 2020-01-10 | 2020-02-26 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_2e4df00c56567428`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=19 |
| 2020-02-27 | 2020-02-27 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_f65835229bfcc150`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=20 |
| 2020-03-26 | 2020-03-26 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_caa543a4df79dbb9`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=21 |
| 2020-04-23 | 2020-04-23 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_8663808543bf3d2c`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=22 |
| 2020-05-28 | 2020-05-28 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_8541cd588019377d`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=23 |
| 2020-07-02 | 2020-07-02 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_e2ff485985906105`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=24 |
| 2020-08-05 | 2020-08-05 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_f2a05458668890aa`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=25 |
| 2020-09-10 | 2020-09-10 | 2026-12-14 | playwright | 있음 (첨부 3/3) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_2ef6b31764fbf4d3`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=26 |
| 2020-10-15 | 2020-10-15 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_eb08377e6bf2ffbd`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=27 |
| 2020-11-26 | 2020-11-26 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_69bc28e44f25be94`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=28 |
| 2020-12-29 | 2020-12-29 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_32b611b25d95a039`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=29 |
| 2021-01-28 | 2021-01-28 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_571f42e0bbb4c717`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=30 |
| 2021-02-18 | 2021-02-18 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_c3b163186da9f603`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=31 |
| 2021-03-04 | 2021-03-04 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_9b64f0f45e929671`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=32 |
| 2021-04-01 | 2021-04-01 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_81e02be8380eeb74`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=33 |
| 2021-05-13 | 2021-05-13 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_7af6ebb5b2935c65`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=34 |
| 2021-06-17 | 2021-06-17 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_fba1a81f9ebc9ce9`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=35 |
| 2021-07-15 | 2021-07-15 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_769baa12ee9ec1ec`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=36 |
| 2021-08-12 | 2021-08-12 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_df0b08c9a0522ad2`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=37 |
| 2021-09-16 | 2021-09-16 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_0300164d11e17013`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=38 |
| 2021-10-21 | 2021-10-21 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_f54ffa8f065c90d2`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=39 |
| 2021-11-18 | 2021-11-18 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_85e497e4378cffc8`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=40 |
| 2021-12-16 | 2021-12-16 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_1b10dd4d9e74dd99`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=41 |
| 2022-01-20 | 2022-01-20 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_a6d63104789c5238`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=42 |
| 2022-02-17 | 2022-02-17 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=43 |
| 2022-03-17 | 2022-03-17 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_f56b731c3b1f9427`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=44 |
| 2022-04-21 | 2022-04-21 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_4315a505797d73f1`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=45 |
| 2022-04-29 | 2022-04-29 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_5554efef72a5c46a`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=46 |
| 2022-05-19 | 2022-05-19 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_50582632a9805195`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=47 |
| 2022-06-23 | 2022-06-23 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_812bf32160528bda`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=48 |
| 2022-07-21 | 2022-07-21 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_e71dc0c8c2bbfc5e`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=49 |
| 2022-08-18 | 2022-08-18 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_d4271279913c3ae4`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=50 |
| 2022-09-22 | 2022-09-22 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_3287a423bc9cd05d`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=51 |
| 2022-10-20 | 2022-10-20 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_4abced52e47cd017`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=52 |
| 2022-11-17 | 2022-11-17 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_1d9de68866878607`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=53 |
| 2022-12-15 | 2022-12-15 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_a910ada87897c7b6`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=54 |
| 2023-01-18 | 2023-01-18 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_2ab60c329b97996b`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=55 |
| 2023-02-15 | 2023-02-15 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_75d2740357df560c`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=56 |
| 2023-03-15 | 2023-03-15 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_da896dfa452968e4`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=57 |
| 2023-03-29 | 2023-03-29 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_3bd02bc52a3a669d`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=58 |
| 2023-04-19 | 2023-04-19 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_fe056725e5894c95`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=59 |
| 2023-05-17 | 2023-05-17 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_9d1bc4a40a9b4ebc`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=60 |
| 2023-06-21 | 2023-06-21 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버운용 (`clm_a674d720a4379014`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=61 |
| 2023-07-26 | 2023-07-26 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_e75ec1d7993afeaa`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=62 |
| 2023-08-23 | 2023-08-23 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_46ebeeaa9535422a`, 서비스명 윗행 승계) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=63 |
| 2023-09-20 | 2023-09-20 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=64 |
| 2023-10-25 | 2023-10-25 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=65 |
| 2023-11-15 | 2023-11-15 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=66 |
| 2023-12-20 | 2023-12-20 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=67 |
| 2024-01-24 | 2024-01-24 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=68 |
| 2024-01-29 | 2024-01-29 | 2026-12-14 | playwright | 있음 (첨부 4/4) | 있음 | 있음 | - | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=69 |
| 2024-02-28 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_190eb646c907355d`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=70 |
| 2024-03-20 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_aa87479f92148eba`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=71 |
| 2024-04-24 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_20360720740fde94`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=72 |
| 2024-05-22 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_96cba51e660d9e5c`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=73 |
| 2024-06-26 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_1ecf58fe833444bc`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=74 |
| 2024-07-17 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_d18d933f8a9bd98c`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=75 |
| 2024-08-28 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_d635b7314e76fa1e`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=76 |
| 2024-09-25 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_dfb2788f6dbf99c6`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=77 |
| 2024-10-23 | - | 2026-12-14 | playwright | 있음 | 있음 | 있음 | outsourcing: 서비스에 필요한 서버 운용 (`clm_5e611114257b9487`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=78 |
| 2024-11-20 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_f638298f337045f8`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=79 |
| 2024-12-18 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_cf8edb07eb56af3b`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=80 |
| 2025-01-22 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_7cfa24493a47491b`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=81 |
| 2025-02-26 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_f549d68e1496c121`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=82 |
| 2025-03-26 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_0e9a8fa244b72c83`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=83 |
| 2025-04-23 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_d8b7731e4b6e86cf`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=84 |
| 2025-05-28 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_790189cc750b33bf`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=85 |
| 2025-06-25 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_d3dabe664706f68c`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=86 |
| 2025-07-11 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_3246ebd07347618c`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=87 |
| 2025-07-23 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_2bd32ad946286e4f`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=88 |
| 2025-08-07 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_579dc9955b0082ff`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=89 |
| 2025-08-27 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_e804c12ef69d49d4`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=90 |
| 2025-09-24 | - | 2026-12-13 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_cf3056d92b7e8024`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=91 |
| 2025-09-24 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_b332b37455f6d52b`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=91 |
| 2025-10-13 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_002edb2be687847b`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=92 |
| 2025-10-29 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_1bb4b69571c5845f`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=93 |
| 2025-11-26 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_60e57b953044d0e7`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=94 |
| 2025-12-24 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_66093a65c72c566c`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=95 |
| 2026-01-28 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_43ad71402058e475`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=96 |
| 2026-02-25 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_b5aab8313bbf42b4`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=97 |
| 2026-03-25 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_06f0c45082799bbe`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=98 |
| 2026-04-29 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_3ba10c766e810f3e`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=99 |
| 2026-05-27 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_0fc1fa9d49fe2031`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=100 |
| 2026-06-24 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_8490bff833a14a32`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=101 |
| 2026-07-01 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_b8be9e85a62d9b28`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=102 |
| 2026-07-29 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_a4ba6f83b3d6c6e9`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=103 |
| 2026-08-19 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_94b663441654c926`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=104 |
| 2026-09-02 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_f9abe36396cbdc1f`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=105 |
| 2026-09-30 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_f110d9af549f4936`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=106 |
| 2026-10-28 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_4dc69d5196905610`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=107 |
| 2026-11-25 | - | 2026-12-13 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_c1ce10cfad79d451`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy |
| 2026-11-25 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: 서비스에 필요한 서버 운용 (`clm_2be76b7373114542`) | https://privacy.sktelecom.com/view.do?ctg=policy&name=policy |

- 이름은 있으나 주장이 없는 버전(추출 누락 후보): 2018-09-01, 2018-10-05, 2018-10-12, 2018-10-26, 2018-11-23, 2018-12-14, 2019-01-30, 2019-02-22
- 주장은 없지만 원문에서 서비스명 근처에 SK플래닛이 있는 버전(PDF 표 추출 누락 후보, 원문 확인 필요): 2022-02-17, 2023-09-20, 2023-10-25, 2023-11-15, 2023-12-20, 2024-01-24, 2024-01-29
- 2019-10-17 버전에서 처음 기재됐다. 직전 목록 버전(2019-08-28)에는 없었다
- 첫 기재 이전 버전 8개(2018-09-01~2019-02-22)는 본문에 위탁·제공 목록이 없다(팝업·첨부로 추정). 이 기간의 관계 유무는 공개 원문으로 판단할 수 없다
- 목록은 있으나 SK플래닛이 없는 버전: 2019-05-01, 2019-06-24, 2019-08-28

**행복커넥트**

| 시행일 | 목록 날짜 | 최초 수집 | 수집 방법 | 관계 목록 | SK플래닛 이름 | 원문 근접 | 맞는 주장 | URL |
|---|---|---|---|---|---|---|---|---|
| 2017-11-10 | - | 2021-03-02 | wayback | **없음** | 없음 | - | - | http://happyconnect.co.kr/html/sub5_1.php |
| 2017-11-10 | - | 2022-01-24 | wayback | **없음** | 없음 | - | - | http://happyconnect.co.kr/html/sub5_1.php |
| 2017-11-10 | - | 2026-12-13 | playwright | **없음** | 없음 | - | - | http://happyconnect.co.kr/html/sub5_1.php |

### S09 OK캐쉬백 기부금 처리 (밀알복지재단) (outsourcing: 기부금영수증 관련 개인정보 수집·전달)

**밀알복지재단**

| 시행일 | 목록 날짜 | 최초 수집 | 수집 방법 | 관계 목록 | SK플래닛 이름 | 원문 근접 | 맞는 주장 | URL |
|---|---|---|---|---|---|---|---|---|
| 2018-06-11 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_230cbc883bd028e2`) | https://www.miral.org/etc/privacy_180611.do |
| 2018-12-06 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_e69ad8ca28be1fc7`) | https://www.miral.org/etc/privacy_181206.do |
| 2019-03-11 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_d6971dcd864e978e`) | https://www.miral.org/etc/privacy_190311.do |
| 2019-07-17 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호,이름,기부금액)수집대행 및 전달 (`clm_31d781a72a031804`) | https://www.miral.org/etc/privacy_190717.do |
| 2021-08-18 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액)수집대행 및 전달 (`clm_e269f0b8f41aebe4`) | https://www.miral.org/etc/privacy_210818.do |
| 2022-10-06 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액)수집대행 및 전달 (`clm_6728bf63aa205175`) | https://www.miral.org/etc/privacy_221006.do |
| 2023-05-29 | - | 2026-12-13 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_1f5cd7a83f45a93b`) | https://www.miral.org/etc/privacy_230529.do |
| 2023-10-04 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_d840aa9b8414bc57`) | https://www.miral.org/etc/privacy_231004.do |
| 2024-06-19 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_6cb1d52c1ae4b8ea`) | https://www.miral.org/etc/privacy_240619.do |
| 2025-03-31 | - | 2026-12-13 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행  (`clm_c85769eca541ddad`) | https://www.miral.org/etc/privacy_250331.do |
| 2025-07-29 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 세액공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행  (`clm_7000fac20e97c02d`) | https://www.miral.org/etc/privacy_250729.do |
| 2026-09-03 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금의 세제혜택을 위하여 국세청 전자기부금영수증 등록 및 기부금영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행 및 전달 (`clm_dd7d8a8fb85517aa`) | https://www.miral.org/etc/privacy_260903.do |
| 2026-12-01 | - | 2026-12-13 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금의 세제혜택을 위하여 국세청 전자기부금영수증 등록 및 기부금영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액 등) 수집 대행 및 전달 (`clm_753daf8e14958081`) | https://www.miral.org/etc/privacy.do |

- 수집한 가장 이른 버전부터 기재돼 있다. 실제 시작은 더 이를 수 있다

### S10 OK캐쉬백 기부금 처리 (플랜코리아·세이브더칠드런) (outsourcing: 기부금 관련 개인정보 수집·전달)

**플랜코리아**

| 시행일 | 목록 날짜 | 최초 수집 | 수집 방법 | 관계 목록 | SK플래닛 이름 | 원문 근접 | 맞는 주장 | URL |
|---|---|---|---|---|---|---|---|---|
| 미상 | - | 2026-12-13 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_83e417c9f5d1e4dc`) | https://www.plankorea.or.kr/additional/privacy-policy/ |

**세이브더칠드런**

| 시행일 | 목록 날짜 | 최초 수집 | 수집 방법 | 관계 목록 | SK플래닛 이름 | 원문 근접 | 맞는 주장 | URL |
|---|---|---|---|---|---|---|---|---|
| 2018-12-22 | - | 2026-12-13 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_b29b961fe1217617`) | https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1 |
| 2023-03-20 | - | 2026-12-14 | playwright | 있음 | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_4da48327ac7875e8`) | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=604&CATEGORY_NO=2&INDEX=11&FLAG=use |
| 2023-05-17 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=624&CATEGORY_NO=2&INDEX=10&FLAG=use |
| 2023-07-27 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=664&CATEGORY_NO=2&INDEX=9&FLAG=use |
| 2023-11-03 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=684&CATEGORY_NO=2&INDEX=8&FLAG=use |
| 2024-05-30 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=724&CATEGORY_NO=2&INDEX=7&FLAG=use |
| 2024-09-10 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=744&CATEGORY_NO=2&INDEX=6&FLAG=use |
| 2025-02-13 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=764&CATEGORY_NO=2&INDEX=5&FLAG=use |
| 2025-03-11 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=784&CATEGORY_NO=2&INDEX=4&FLAG=use |
| 2025-11-25 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=824&CATEGORY_NO=2&INDEX=3&FLAG=use |
| 2026-07-23 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=844&CATEGORY_NO=2&INDEX=2&FLAG=use |
| 2026-09-08 | - | 2026-12-14 | playwright | **없음** | 없음 | - | - | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=864&CATEGORY_NO=2&INDEX=1&FLAG=use |
| 2026-11-03 | - | 2026-12-14 | playwright | 있음 (첨부 1/1) | 있음 | - | outsourcing: OK캐쉬백 포인트로 결제한 기부금 소득공제를 위하여 국세청 연말정산 간소화 서비스 자료 제공 및 기부금 영수증 발급을 위한 개인정보(주민등록번호, 이름, 기부금액) 수집 대행 및  (`clm_c45b5a156f7f3145`) | https://www.sc.or.kr/help/page02.do?pageIndex=1&ID=884&CATEGORY_NO=2&INDEX=0&FLAG=use |

- 수집한 가장 이른 버전부터 기재돼 있다. 실제 시작은 더 이를 수 있다

### S11 행복충전 / 행복1톤 (operation: 앱 및 고객 DB 운영, 프로모션·이벤트 운영)

**SK가스**

| 시행일 | 목록 날짜 | 최초 수집 | 수집 방법 | 관계 목록 | SK플래닛 이름 | 원문 근접 | 맞는 주장 | URL |
|---|---|---|---|---|---|---|---|---|
| 2020-01-30 | - | 2021-01-17 | wayback | 있음 | 있음 | - | third_party_provision: 맞춤형 고객 혜택(맞춤형 정보, 쿠폰 등 제공) (`clm_836c049d83bdc1a8`); outsourcing: 모바일 어플리케이션 및 고객 DB운영, 프로모션 및 이벤트 기획/운영 (`clm_a42d2389571dfc63`) | https://www.happylpg.com/etc/privacy.aspx |
| 2022-05-17 | - | 2022-07-17 | wayback | 있음 | 있음 | - | third_party_provision: 맞춤형 고객 혜택 (맞춤형 정보, 쿠폰 등 제공) (`clm_552de2df2b34159f`); outsourcing: 모바일 어플리케이션 및 고객 DB운영, 프로모션 및 이벤트 기획/운영 (`clm_58ddb4e097bd9f4d`) | https://www.happylpg.com/etc/privacy.aspx |
| 2023-07-19 | - | 2023-09-24 | wayback | 있음 | 있음 | - | outsourcing: 모바일 어플리케이션 및 고객 DB운영, 프로모션 및 이벤트 기획/운영 (`clm_990d9df4659a5a5b`) | https://www.happylpg.com/etc/privacy.aspx |
| 미상 | - | 2025-01-22 | wayback | 있음 | 있음 | - | outsourcing: 모바일 어플리케이션 및 고객 DB운영, 프로모션 및 이벤트 기획/운영 (`clm_c2ac7809f903ab9a`) | https://www.happylpg.com/etc/privacy.aspx |
| 미상 | - | 2026-08-15 | playwright, wayback | 있음 | 있음 | - | third_party_provision: · OK 캐쉬백 서비스 가입 및 서비스 제공 · OK 캐쉬백 제휴 가맹점과의 각종 포인트 정산 · OK 캐쉬백 서비스 제공 관련 고지사항 전달, 본인의사 확인, 서비스 관련 상담, (`clm_a210fc285cc4c2dd`); outsourcing: · 모바일 어플리케이션 및 고객 DB운영 · 프로모션 및 이벤트 기획/운영 (`clm_fd6899d2637ea208`) | https://www.happylpg.com/etc/privacy.aspx |

- 수집한 가장 이른 버전부터 기재돼 있다. 실제 시작은 더 이를 수 있다

## 내부 확인 항목

공개 방침으로 확인할 수 없는 항목이다. 사례 판정은 바꾸지 않았다. 내부 자료(계약서, 자산대장, 개인정보 처리 시스템 목록)로 확인한다.

- **S01 행복커뮤니티 / 인공지능 돌봄** (`db_confirmed`)
  - 현재 유효한 위탁·운영 계약서와 계약 기간
  - SK플래닛이 맡은 시스템·데이터 범위와 개인정보 처리 항목, 보관 위치
  - 내부 자산대장·개인정보 처리 시스템 목록 등록 여부
  - 위탁자의 수탁자 교육·점검 기록, 재위탁 여부
  - SK텔레콤: 공개 원문상 2019-10-17 버전에서 처음 기재됐다. 직전 목록 버전(2019-08-28)에는 없었다. 계약 시작일과 대조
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
  - 플랜코리아: 시행일이 표시된 과거 버전이 없어 시작 시점을 공개 자료로 알 수 없음
  - 세이브더칠드런: 수집한 가장 이른 버전(2018-12-22)부터 기재됨. 실제 시작 시점은 계약서로 확인
- **S11 행복충전 / 행복1톤** (`db_confirmed`)
  - 현재 유효한 위탁·운영 계약서와 계약 기간
  - SK플래닛이 맡은 시스템·데이터 범위와 개인정보 처리 항목, 보관 위치
  - 내부 자산대장·개인정보 처리 시스템 목록 등록 여부
  - 위탁자의 수탁자 교육·점검 기록, 재위탁 여부
  - SK가스: 수집한 가장 이른 버전(2020-01-30)부터 기재됨. 실제 시작 시점은 계약서로 확인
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

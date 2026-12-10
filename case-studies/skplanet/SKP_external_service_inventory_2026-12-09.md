# SK플래닛 연관 외부 사업 및 IT 서비스 보안관리 사각지대 조사

- 조사 기준일: 2026-12-09
- 조사 방식: 공개자료 기반 수동 조사(OSINT), 1차 후보 인벤토리
- 용도: 내부 사업·자산대장·개인정보처리시스템·보안진단 이력 대조

## 1. 조사 목적 및 결론

SK플래닛이 사회적기업, 복지기관, 소셜벤처 및 외부 고객사 명의의 IT 서비스에 관여하는 사례를 식별하여, 대표 브랜드나 사내 도메인 중심의 자산 관리에서 누락될 수 있는 보안관리 대상을 확인한다. 기존 AIR/HAPPY 점검에서 출발하되, 공통 플랫폼 사용 여부가 확인되지 않은 외부 협력사업도 별도로 포함한다.

공개 근거가 가장 구체적인 사례는 **행복커뮤니티(서버 운영), 해피해빗(개발·운영 실적), 행복충전(앱·고객 DB 운영), 밀알복지재단 및 플랜코리아(기부금 관련 개인정보 처리 위탁), 동탄성심병원(스마트 병실 구축)**이다. 실버프렌드는 2025년 기존 기기 기반 사업에서 스마트폰 기반 AI 메모리 케어로 전환되었으며, 신규 사업에서 SK플래닛의 그림 생성 기술 협력이 확인된다. 크레파스솔루션은 고객 데이터 활용 공동사업 계약이 확인되므로 별도 데이터 연계 관리 대상으로 검토한다.

이번 결과는 **확정 보안관리 누락 목록이 아니다.** 공개 자료가 입증하는 사업 관계, 실제 서비스 식별 정보, 운영 책임은 각각 다른 개념이다. 동일 백엔드가 여러 브랜드·사업을 지원할 수 있고, 과거 계약이 현재에도 유효하다고 단정할 수 없다.

## 2. 조사 방법과 판정 기준

### 2.1 조사 경로

1. 기업 공식 소개 및 보도자료: 법인, 사업 구조, 협력 관계, 사업 시기 확인.
2. 서비스 홈페이지 및 공식 앱 마켓: 서비스 주소, 앱 표시명, 개발자, 등록·업데이트 이력 확인.
3. 개인정보처리방침: 개인정보처리자, 위탁·재위탁·제3자 제공 관계, 업무 범위, 적용일 및 이전 방침 확인.
4. 개발·운영 협력사 실적: 계약 상대와 시스템 구축·운영 이력 확인.
5. 내부 검증: 서비스 및 개인정보 처리 자산 등록, 계약 유효성, 실제 운영 주체, 종료·이관 여부 확인.

### 2.2 관계 분류

| 구분 | 판단 기준 | 유의사항 |
|---|---|---|
| A-운영 | 공개 처리방침에 SK플래닛의 서버·앱·DB 운영이 명시 | 현재 게시된 문구와 실제 계약·운영 상태는 별도 대조 |
| A-처리 | 공개 처리방침에 SK플래닛의 개인정보 수집·전달 등 위탁업무 명시 | 시스템 전체 운영을 의미하지 않음 |
| B-구축 | 실제 구축 또는 운영 실적, 구체적 기술 협력 확인 | 사업 완료·이관·종료 이후 현재 책임은 별도 확인 |
| C-연계 | 공동사업 계약, 결제·멤버십 연계 근거 | 실제 데이터 흐름 또는 별도 IT 자산 존재 미확정 |
| D-후보 | 관련 기업의 서비스 또는 과거 조사에서 제기된 후보 | SK플래닛 관여 미입증; 확정 목록과 분리 |

각 항목은 근거 유형과 공개 근거 시점을 함께 표시한다. 사업 간 연관성과 지분 관계는 구분하며, 공통 CI는 지분·계약·인프라 공유의 근거로 사용하지 않는다.

## 3. 기업·기관 관계 및 사업 구조

| 기업·기관 | 주요 사업 | SK플래닛과 확인된 관계 | 관련 서비스 | 공식·근거 자료 |
|---|---|---|---|---|
| 행복커넥트(구 행복한에코폰) | 돌봄·자원순환·교통약자 지원 | 행복커뮤니티 서버 운영, 해피해빗 사업 실적 | 행복커뮤니티, 해피해빗·에코얼라이언스; 착한셔틀·AI 안부든든은 후보 | [기관 홈페이지](https://www.happyconnect.co.kr), [AI 돌봄 방침](https://www.aicare.biz/개인정보처리방침), [앱 자료](https://m.onestore.co.kr/v2/ko-kr/app/0000752260/about) |
| 행복ICT | IT 운영·SI·SW 개발용역 | SK플래닛 홈페이지 운영·유지보수 이력; 밀알복지재단의 과거 별도 수탁사 | SKP 홈페이지; 과거 기부·자원봉사 서비스 조사 후보 | [기업 개요](https://www.happyict.co.kr/company/intro.do), [포트폴리오](https://www.happyict.co.kr/portfolio/portfolioView.do?boardSeq=300) |
| 행복나래 | SCM·사회적 가치 사업 | 행복얼라이언스 운영, SKP 포인트·멤버십 연계 접점 | 행복얼라이언스, 스피드몰·Social Value Connect(후보) | [기업 개요](https://www.happynarae.com/happy2/about/intro.jsp), [행복얼라이언스 방침](https://happyalliance.org/policy) |
| 행복그린넷 | SK 사회적기업 | 공통 CI 참여; SKP IT 사업 관계 미확인 | 미확인 | [공통 CI 기사](https://www.mt.co.kr/industry/2021/01/15/2021011510441252230) |
| 행복나눔재단·행복얼라이언스 | 사회공헌·사회문제 해결 | 과거 Syrup 멤버십 연계; 행복얼라이언스 운영 주체는 현재 공개 방침상 행복나래 | 행복두끼 기부, 과거 서포터즈 | [기부 웹](https://www.happyalliance.org/donation), [과거 멤버십 안내](https://service2.50plus.or.kr/org/detail.do?id=42413) |
| SK텔레콤 | ICT·AI 서비스 | 행복커뮤니티 서버 운영 위탁, 해피해빗 공동사업 | 행복커뮤니티, 해피해빗 | [SKT 개인정보처리방침](https://privacy.sktelecom.com/view.do?ctg=policy&name=policy) |
| SK하이닉스·독거노인종합지원센터 | 시니어 돌봄 및 복지 | 신규 메모리 케어의 AI 그림 기술 협력 | 실버프렌드, 시니어 AI 메모리 케어, 도란도란 | [SK하이닉스 사업 소개](https://news.skhynix.co.kr/senior-ai-memory-care-project/), [기술협력 기사](https://www.hnrsm.com/news/view.php?no=160768) |
| 한림대학교의료원 | 의료 서비스 | 동탄성심병원 스마트 병실 구축 공동사업 | 스마트 병실, HICU 연관 사업 | [SKP 보도자료](https://www.skplanet.com/pr/newsView?cPage=0&sKey=&sSeq=743&sWord=), [실제 개소 기사](https://www.hkn24.com/news/articleView.html?idxno=331615) |
| 크레파스솔루션 | 대안신용평가 | 2023년 SKP 고객 데이터 활용 모델 공동개발 계약 | 대안신용평가, 스마트폰 Score(연계 범위 미확인) | [공동사업 계약](https://happyalliance.org/news/view?togetherStorySeq=299), [처리방침](https://www.crepass.com/board/board.php?bbsid=privacy&idx=13) |
| 밀알복지재단 | 복지·기부 | OK캐쉬백 기부금 관련 개인정보 처리 수탁 | OK캐쉬백 기부 연계 | [2026년 방침](https://www.miral.org/etc/privacy.do), [2023년 방침](https://www.miral.org/etc/privacy_230529.do) |
| 플랜코리아 | 국제 아동복지·후원 | OK캐쉬백 기부금 관련 개인정보 처리 수탁 | OK캐쉬백 기부 연계 | [처리방침](https://www.plankorea.or.kr/additional/privacy-policy/) |
| 세이브더칠드런 | 국제 아동복지·후원 | 과거 OK캐쉬백 기부금 관련 개인정보 처리 수탁 | OK캐쉬백 기부 연계 | [과거 처리방침](https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1) |
| SK가스 | LPG·에너지 및 멤버십 | 앱·고객 DB 운영 수탁 | 행복충전·행복1톤 | [처리방침](https://www.happylpg.com/etc/privacy.aspx), [공식 앱](https://play.google.com/store/apps/details?id=com.skgas.membership) |
| 유니온플레이스·솔레오 | SI/SM·IT 개발 | SKP 명의 해피해빗 운영 실적 | 해피해빗·에코얼라이언스 | [유니온플레이스 실적](https://www.unionplace.co.kr/business/business_SiSm.html), [솔레오 연혁](https://soleo.kr/company/history) |

2021년 SK의 사회적기업 4곳(행복나래·행복커넥트·행복ICT·행복그린넷)과 장애인표준사업장 7곳에 공통 CI를 적용한 사실은 조사 시작점을 제공한다. 다만 이 사실만으로 개별 시스템의 SKP 관련성을 인정하지 않는다. [행복ICT 공지](https://www.happyict.co.kr/happystory/happystoryView.do?boardSeq=366), [4개사 명시 기사](https://www.mt.co.kr/industry/2021/01/15/2021011510441252230).

### 3.1 관계도(사업·위탁 관계, 실제 네트워크 연결도 아님)

```mermaid
flowchart LR
    SKP[SK플래닛]
    SKT[SK텔레콤]
    HC[행복커넥트]
    ICT[행복ICT]
    HN[행복나래 / 행복얼라이언스]
    HY[SK하이닉스 / 복지기관]
    HL[한림대동탄성심병원]
    CR[크레파스솔루션]
    NGO[밀알복지재단 / 플랜코리아]
    GAS[SK가스]
    V[유니온플레이스 / 솔레오]
    SKT -->|서버 운영 위탁| SKP
    SKT -->|AI 돌봄·환경사업| HC
    SKP ---|해피해빗 개발·운영 실적| HC
    V -->|해피해빗 운영 실적| SKP
    ICT -->|웹사이트 유지보수 이력| SKP
    HN ---|포인트·멤버십 연계| SKP
    HY ---|AI 그림 기술 협력| SKP
    HL ---|스마트 병실 구축| SKP
    CR ---|대안신용평가 공동계약| SKP
    NGO -->|기부 관련 개인정보 처리 위탁| SKP
    GAS -->|앱·고객 DB 운영 위탁| SKP
```

## 4. 서비스 인벤토리 — 직접 관계 또는 사업 연계 근거 확보

아래 12개 행은 서비스·사업 관계 단위이며, 독립적인 정보시스템 12개를 의미하지 않는다. 특히 기부 연계와 해피해빗 관련 프로젝트는 중복 자산 가능성이 있다. '공개 URL'은 고객용 접점 또는 공식 안내 사이트만 표시한다. 실제 운영·접속 가능 여부, 내부 API·관리자 시스템 주소는 미검증이다.

| ID | 서비스/사업 | 관계 기관 | 공개 웹·앱 | SKP 관계 / 근거 시점 | 개인정보처리방침 | 분류 / 우선순위 |
|---|---|---|---|---|---|---|
| S01 | 행복커뮤니티 / 인공지능 돌봄 | SKT·행복커넥트 | [AI Care](https://www.aicare.biz) (서비스 안내·방침); 전용 앱 미확인 | 서버 운영; SKT 현재 공개 방침에서 확인 | [SKT](https://privacy.sktelecom.com/view.do?ctg=policy&name=policy), [행복커넥트 2025.04.01 방침](https://www.aicare.biz/개인정보처리방침) | A-운영 / P1 |
| S02 | 해피해빗 / 에코시스템 | 행복커넥트·SKT, 유니온플레이스 | [happyhabit.co.kr](https://www.happyhabit.co.kr) (원스토어 기재 주소), [원스토어](https://m.onestore.co.kr/v2/ko-kr/app/0000752260/about) | 2023~24 운영, 2025년 이후 개발·운영 실적 | 자체 방침 본문 미확보; [협력사 실적](https://www.unionplace.co.kr/business/business_SiSm.html) | B-구축 / P1 |
| S03 | 해피해빗 에코얼라이언스 | 솔레오·해피해빗 사업군 | 전용 서비스 URL·앱 미확인 | 2023.01 운영 실적 | 별도 방침 미확인; [솔레오 연혁](https://soleo.kr/company/history) | B-구축 / P2; S02 중복 여부 확인 |
| S04 | 실버프렌드 / 시니어 AI 메모리 케어 | SK하이닉스·독거노인종합지원센터 | 실버프렌드 앱 존재 확인; 공식 앱스토어·웹 URL 미확인 | 2025년 그림 생성 기술 협력, 기기 중심 사업에서 신규 앱 방식으로 전환 | 전용 방침 미확보; [공식 사업 소개](https://news.skhynix.co.kr/senior-ai-memory-care-project/), [기술협력 기사](https://www.hnrsm.com/news/view.php?no=160768) | B-구축(기술협력) / P1 |
| S05 | 스마트 병실 / 동탄성심병원 | 한림대학교의료원 | 전용 공개 URL·앱 미확인; 병원 홈페이지로 대체하지 않음 | 2020.08 협약, 2023.02 개소 및 SKP 클라우드 기반 EMR/PACS 연계 구축 보도 | 전용 방침 미확보; [공식 협약](https://www.skplanet.com/pr/newsView?cPage=0&sKey=&sSeq=743&sWord=), [개소 기사](https://www.hkn24.com/news/articleView.html?idxno=331615) | B-구축 / P1 |
| S06 | 대안신용평가 공동사업 | 크레파스솔루션 | [사업자 사이트](https://www.crepass.com), 방침에서 스마트폰 Score 앱 언급; SKP 연계 전용 주소 미확인 | 2023.11 고객 데이터 활용 모델 공동개발 계약 | [2026.02.23 방침](https://www.crepass.com/board/board.php?bbsid=privacy&idx=13), [계약 기사](https://happyalliance.org/news/view?togetherStorySeq=299); 현 방침에 SKP 표기 미발견 | C-연계 / P1 |
| S07 | 행복두끼 기부 | 행복얼라이언스·행복나래 | [기부 웹](https://www.happyalliance.org/donation) | 결제수단에 OK캐쉬백·SK pay 표기; SKP의 해당 웹 운영 근거는 없음 | [2026.06.01 방침](https://happyalliance.org/policy); SKP 표기 미발견 | C-연계 / P2 |
| S08 | 행복얼라이언스 서포터즈 | 행복얼라이언스·서울시50플러스재단 | 과거 Syrup Wallet 앱 멤버십 카드 | 2017년 멤버십 연계 안내; 현재 상태 미확인 | [과거 모집 안내](https://service2.50plus.or.kr/org/detail.do?id=42413), [현 행복얼라이언스 방침](https://happyalliance.org/policy) | C-연계(과거) / P3 |
| S09 | OK캐쉬백 기부금 처리 | 밀알복지재단 | OK캐쉬백 앱 내 기부 서비스 이력; [재단 사이트](https://www.miral.org)는 기관 사이트 | 2026.09.03 방침에서 전자기부금영수증 관련 개인정보 수집·전달 위탁 | [현재 방침](https://www.miral.org/etc/privacy.do), [2023년 방침](https://www.miral.org/etc/privacy_230529.do) | A-처리 / P1 |
| S10 | OK캐쉬백 기부금 처리 | 플랜코리아·세이브더칠드런 | OK캐쉬백 기부 연계; 별도 전용 URL 미확인 | 플랜코리아 공개 방침 및 세이브더칠드런 과거 방침에서 개인정보 수집·전달 위탁 | [플랜코리아](https://www.plankorea.or.kr/additional/privacy-policy/), [세이브더칠드런 과거 방침](https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1) | A-처리(플랜) / A-처리 과거(세이브더칠드런) / P1~P2; S09 공통화 확인 |
| S11 | 행복충전 / 행복1톤 | SK가스 | [happylpg.com](https://www.happylpg.com), [Android](https://play.google.com/store/apps/details?id=com.skgas.membership), [iOS](https://apps.apple.com/kr/app/행복1톤/id6468985852) | 앱 및 고객 DB 운영, 프로모션·이벤트 운영 위탁 | [SK가스 행복충전 방침](https://www.happylpg.com/etc/privacy.aspx) | A-운영 / P1 |
| S12 | SK플래닛 공식 웹사이트 | 행복ICT | [skplanet.com](https://www.skplanet.com) | 행복ICT 콘텐츠 업데이트·유지보수 이력 | [행복ICT 포트폴리오](https://www.happyict.co.kr/portfolio/portfolioView.do?boardSeq=300); 현재 위탁계약 미확인 | B-구축(과거) / P3; 기존 자산 비교 기준 |

우선순위는 실제 취약성 또는 외부 노출 여부의 판정이 아니다. P1은 운영·개인정보 처리 또는 의료·복지·신용정보 연계 확인 우선, P2는 연계 구조 또는 중복 시스템 확인, P3는 과거 사업·기존 자산 여부 확인을 의미한다.

## 5. 추가 확인 후보 — 확정 인벤토리와 분리

| ID | 서비스/사업 | 관련 기관 | 공개 식별 정보 | 확인 사항·근거 |
|---|---|---|---|---|
| C01 | 착한셔틀 | 행복커넥트 | [Google Play](https://play.google.com/store/apps/details?id=kr.co.happyconnect.goodshuttle) | 앱 개발자 행복커넥트, 위치·승하차 관리 기능 확인; SKP 관여 미확인 |
| C02 | AI 안부든든 | 행복커넥트·SKT·한전·지자체 | 앱/관리 시스템 존재, 전용 URL·공식 앱 등록 미확인 | SKT 방침에 행복커넥트 대상 데이터 제공 명시; SKP는 해당 서비스의 수탁사로 확인되지 않음. [안양시 협약](https://www.anyang.go.kr/main/selectBbsNttView.do?bbsNo=1984&integrDeptCode=&key=4529&nttNo=431191&pageIndex=5&searchCnd=all&searchCtgry=&searchKrwd=), [2026.08 남부발전 사업](https://www.kospo.co.kr/kospo/216/subview.do?enc=Zm5jdDF8QEB8JTJGYmJzJTJGa29zcG8lMkY5NSUyRjExMjU2NyUyRmFydGNsVmlldy5kbyUzRg%3D%3D) |
| C03 | AI 콜 케어 / AI 콜 | 행복커넥트·SKT 관련 | 전용 웹·앱 미확인 | SKT 방침의 AI 콜 관련 데이터 처리 항목과 동일 사업인지, 별도 시스템인지 확인. [SKT 방침](https://privacy.sktelecom.com/view.do?ctg=policy&name=policy) |
| C04 | 도란도란 / 기존 실버프렌드 | SK하이닉스·독거노인종합지원센터 | 과거 돌봄 모니터링 시스템; URL 미확인 | 기존 기기·데이터 기반 서비스와 신규 앱 간 이관·폐기 범위, SKP 책임 확인. [2019년 사업 소개](https://news.skhynix.co.kr/good-skill/), [2025년 전환](https://news.skhynix.co.kr/senior-ai-memory-care-project/) |
| C05 | 스마트 병실 확대 / HICU 및 컨소시엄 | 한림대의료원 산하 병원, 기타 참여 기관 | 전용 주소 미확인 | 2020년 산하병원 확대 계획은 확인되나 개별 병원 실제 적용·SKP 운영 범위 미확인. [공식 협약](https://www.skplanet.com/pr/newsView?cPage=0&sKey=&sSeq=743&sWord=) |
| C06 | SCM·사회적 가치 플랫폼 | 행복나래 | [스피드몰](https://www.speedmall.co.kr), [Social Value Connect](https://www.socialvalueconnect.com); HAVIS는 별도 확인 | 행복나래 공식 소개에 앞의 두 사이트 명시; SKP 연계·운영 관여 미확인. [공식 소개](https://www.happynarae.com/happy2/about/intro.jsp) |
| C07 | T-together / GiveU / WithU | 과거 행복ICT 관련 조사 후보 | 전용 URL 및 앱 미확인 | 앞선 조사 후보를 유지하되 이번 원문 재검증에서 직접 관계 근거를 확보하지 못했으므로 미확정. 운영·종료 이력부터 확인 |
| C08 | 포용적 금융 플랫폼 / 청년5.5 | 행복나눔재단·우리은행·크레파스 관련 과거 후보 | [크레파스 기업 사이트](https://www.crepass.com) | 앞선 조사 후보; S06과 별도 사업인지, 실제 SKP 데이터 연계 여부 및 앱 동일성 미확인 |
| C09 | 행복그린넷 및 장애인표준사업장 관련 IT 서비스 | SK 사회적기업 | 미확인 | 공통 CI 관계만 확인; SKP가 구축·운영한 IT 서비스 추가 공개자료 조사 필요 |
| C10 | 기타 NGO 기부 연계(굿네이버스 등) | 복지기관 | 전용 주소 미확인 | SKP의 최신 수탁·데이터 제공 관계 재확인 필요. 이번 조사에서 직접 근거를 확보한 기관(S09~S10)과 분리 |

## 6. 개인정보처리방침 교차 검증 결과

| 확인 서비스 | 방침·적용 시기 | 확인된 관계 및 데이터 범주 | 판단 및 추가 확인 |
|---|---|---|---|
| 행복커뮤니티 | [SKT 현 공개 방침](https://privacy.sktelecom.com/view.do?ctg=policy&name=policy); [2025년 공개 버전](https://privacy.sktelecom.com/view.do?ctg=policy&name=policy&seqNo=91) | SK플래닛 및 SK브로드밴드 서버 운영, SK쉴더스 신고·고장처리 지원. 서비스 이용자 정보, 음성명령·기기 상태 등 이용정보 처리 | SKP 수탁 범위와 실제 데이터 보관 및 책임 범위 확인. 복지기관 명의 시스템도 자산대장 확인 |
| 행복커넥트 AI 돌봄 | [2025.04.01 방침](https://www.aicare.biz/개인정보처리방침) | 행복커넥트를 개인정보처리자로 확인 | 본문 전체 및 위탁표 직접 열람 제한; SKT 방침으로 교차 검증했으나 동일한 적용 범위라고 단정하지 않음 |
| AI 안부든든 | [SKT 현 공개 방침](https://privacy.sktelecom.com/view.do?ctg=policy&name=policy) | 행복커넥트 등에게 통신 사용정보·AI 콜 결과정보 제공 명시 | 행복커넥트의 데이터 수신·운영 사실과 SKP의 관여는 별개. 기존 행복커뮤니티와의 공통 시스템 여부 확인 |
| 해피해빗 / 에코얼라이언스 | 자체 방침 미확보 | 협력사 운영 실적과 공식 앱 소개로만 교차 검증 | 개인정보처리자, 개발·운영·재위탁 계약 확인 필요 |
| 밀알복지재단 | [2026.09.03 방침](https://www.miral.org/etc/privacy.do), [2023.05.29 방침](https://www.miral.org/etc/privacy_230529.do), [2025.03.31 방침](https://www.miral.org/etc/privacy_250331.do) | SKP의 기부금 관련 고유식별정보 등 수집 대행·전달. 2023년 행복ICT도 별도 수탁사였으나 2026년 해당 모금 위탁표에는 나타나지 않음 | 과거와 현재 위탁 범위 구분. SKP·행복ICT가 동일 시스템을 사용한다는 증거는 없음. 파기·보유 정책 내부 대조 |
| 플랜코리아 | [공개 방침](https://www.plankorea.or.kr/additional/privacy-policy/) | SKP의 OK캐쉬백 기부 관련 개인정보 수집·전달 위탁 명시 | 밀알복지재단과 공통 처리 시스템인지, 기관별 업무가 분리되는지 확인 |
| 세이브더칠드런 | [과거 방침](https://www.sc.or.kr/help/page02.do?ID=204&pageIndex=1), [과거 개정 공지](https://www.sc.or.kr/news/noticeView.do?NO=69725) | SKP 기부금 개인정보 처리 위탁 이력 | 최신 계약·방침 미확인. 종료 여부 확인 |
| 행복충전 | [공개 방침](https://www.happylpg.com/etc/privacy.aspx) | SKP 앱 및 고객 DB 운영, 프로모션 업무; SK엠앤서비스 등 고객센터 관련 재위탁 표기 | 모바일 앱, DB 관리, 위탁·재위탁 범위 및 최신 계약 확인 |
| 크레파스솔루션 | [2026.02.23 방침](https://www.crepass.com/board/board.php?bbsid=privacy&idx=13) | 웹·스마트폰 Score 앱에 적용; SK플래닛 명칭을 찾지 못함 | 2023년 데이터 활용 계약은 별도 근거로 유지. 가명정보·개인신용정보 처리 형태, 실제 연계 및 종료 여부 확인 |
| 행복얼라이언스 | [2026.06.01 방침](https://happyalliance.org/policy) | 개인정보처리자는 행복나래, SKP 명칭 미발견 | 기부 웹의 포인트 결제 연계 근거는 유지하되 SKP가 전체 사이트를 운영한다고 판단하지 않음 |
| 실버프렌드 / 동탄병원 | 전용 서비스 방침 미확보 | 기술협력 및 구축 근거는 확인 | 앱 개인정보처리방침과 서비스 전용 동의서·위탁업무 범위를 내부 담당 조직에 요청 |

정책에 회사명이 없다는 사실만으로 관여가 없다고 확정하지 않는다. 특히 가명·비식별 데이터, 계약상 개발 역할, 별도의 서비스 동의서 또는 재위탁 계약은 일반 홈페이지 방침에 모두 드러나지 않을 수 있다. 반대로 SKP가 위탁업체로 기재되어도 해당 기관의 전체 IT 시스템을 SKP 자산으로 간주해서는 안 된다.

## 7. 앱 및 서비스 식별 정보

| 서비스 | 앱·웹 등록 식별자 | 근거 / 검증 상태 |
|---|---|---|
| 해피해빗 | 원스토어 상품 ID `0000752260`; `www.happyhabit.co.kr` | [원스토어 상세](https://m.onestore.co.kr/v2/ko-kr/app/0000752260/about), 2020.11.16 출시, 2023.06.09 업데이트 표기. 현재 설치·백엔드 운영 미검증; Android 패키지 재확인 필요 |
| 착한셔틀 | Android `kr.co.happyconnect.goodshuttle` | [Google Play](https://play.google.com/store/apps/details?id=kr.co.happyconnect.goodshuttle); 행복커넥트 개발자 표시, SKP 관여 미확인 |
| 행복1톤 | Android `com.skgas.membership`, iOS `6468985852` | [Android](https://play.google.com/store/apps/details?id=com.skgas.membership), [iOS](https://apps.apple.com/kr/app/행복1톤/id6468985852); 앱 개발자는 SK가스, SKP 역할은 위탁 방침으로 확인 |
| 행복얼라이언스 | [행복두끼 기부 웹](https://www.happyalliance.org/donation) | 결제수단 연계만 확인; 웹 전체 운영 주체는 별도 |
| 실버프렌드 | 2025년 실버프렌드 앱 | [공식 뉴스룸](https://news.skhynix.co.kr/senior-ai-memory-care-project/); 공식 다운로드 링크·패키지 미확인 |
| 스마트폰 Score | 크레파스솔루션 앱 명칭 | [공식 방침](https://www.crepass.com/board/board.php?bbsid=privacy&idx=13); SKP 공동사업의 전용 앱으로 확인된 것은 아님 |
| OK캐쉬백 / Syrup | 기존 SKP 앱 내 기능 | 기부·서포터즈 연계 자료로 확인; 별도 외부 신규 자산으로 집계하지 않음 |
| 동탄 스마트 병실 | 병실 스마트 모니터·태블릿 시스템 | [개소 보도](https://www.hkn24.com/news/articleView.html?idxno=331615); 병원 대표 사이트나 일반 고객가이드 앱을 해당 시스템으로 간주하지 않음 |

## 8. 내부 자산대장 대조 및 확인 요청 사항

### 8.1 확인 순서

1. S01~S12를 사업 담당 부서, 위탁계약, 개인정보처리시스템, IT 자산대장에 각각 대조한다.
2. 공개 근거가 구체적인 P1 업무부터 현재 운영 여부, SKP의 실제 책임 범위, 기존 진단·관제 적용 여부를 확인한다.
3. 중복 사업은 공통 시스템 ID를 부여하여 묶고, 동일 기관이라도 별도 계약·시스템인 경우는 분리한다.
4. D-후보는 내부 계약이나 공식 근거를 추가 확보한 이후에만 확정 목록으로 승격한다.
5. 사업 종료·이관 상태는 담당자 확인과 폐기·이관 증적을 바탕으로 종결한다.

### 8.2 관리 인벤토리 필수 항목

| 필드 | 작성 기준 |
|---|---|
| 사업 ID / 서비스 ID / 공통 시스템 ID | 사업·브랜드와 실제 자산 분리, 중복 제거 |
| 내부 책임 조직 / 담당자 | 사업 담당 및 기술 운영 담당을 구분 |
| 계약 상대 / 법적 역할 | 개인정보처리자·수탁사·재수탁사·제3자 제공 여부 |
| 계약 상태 / 시작·종료일 | 운영 중·종료·이관·미확인 |
| 서비스 식별 정보 | 승인된 내부 자산대장상의 FQDN, 앱 식별자, 시스템 식별자 |
| 데이터 종류 / 보유·파기 | 개인정보·고유식별정보·건강·신용정보 등 범주와 정책 |
| 개발·운영·인프라 주체 | 역할별 책임 및 외부 유지보수 계약 |
| 개인정보처리시스템 등록 | 등록 ID·등록 여부 |
| IT 자산대장 등록 | 등록 ID·등록 여부 |
| 보안진단 / 조치 이력 | 최근 진단 및 미조치 항목, 책임 부서 |
| 보안관제 / 로그 정책 | 관제 적용, 로그 관리 책임, 보존 기준 |
| 종료·이관 증적 | 계정·시스템·데이터 정리 또는 이관 확인 |
| 공개 근거 / 확인일 | 원문 링크 및 방침 시행일, 내부 회신일 |
| 최종 상태 | 관리 확인 / 누락 확인 / SKP 범위 외 / 추가 조사 |

### 8.3 우선 확인 항목

- 행복커뮤니티: 서버 운영 수탁 범위와 기존 HAPPY/AIR 자산·개인정보 처리 등록의 일치 여부.
- 해피해빗: 실제 2025년 이후 운영계약, 에코얼라이언스와 시스템 중복, 앱 서비스 및 백엔드의 종료·운영 상태.
- 행복충전: SKP 앱·DB 운영 범위, SK가스 및 재위탁사 역할 분리.
- 실버프렌드: 구형 기기 기반 사업과 신규 AI 앱을 구분하여 종료·이관·신규 데이터 처리 책임 확인.
- 동탄 스마트 병실: 구축 후 운영·유지보수 책임, 병원정보 연계 및 개별 병원 확장 여부.
- 크레파스솔루션: 계약의 실제 이행과 데이터 처리·제공 구조, 기존 데이터 사업 관리 범위.
- 복지기관 기부: 밀알·플랜·세이브더칠드런 처리 업무의 공통화 여부, 고유식별정보 처리·보유·파기 책임.

## 9. 한계 및 후속 조사

- 본 문서는 공개 검색과 공개 문서의 확인 결과를 통합한 1차 보고서이며, 내부 자산대장·계약·업무 담당자 확인을 수행하지 않았다. 개인메일 검색에서 관련 내부 업무 자료도 확보하지 못했으며 내부 자료의 부재를 의미하지 않는다.
- 서비스 URL, 앱 마켓 등록, 기업 홈페이지는 각각 성격이 다르다. 검색 엔진에 색인되거나 공식 앱에 표시된 주소만으로 현재 운영을 보장하지 않는다. 외부 시스템의 접속 상태, 네트워크 구성, 시스템 내부 식별 정보는 별도로 확인하지 않았다.
- 직접 재검증하지 못한 앞선 조사 후보는 C군에 남겼다. 동명의 실버프렌드 요양업체 등 관계가 확인되지 않은 도메인은 제외했다.
- 검색에 노출된 행복커넥트 AI 돌봄 방침은 전체 본문 직접 열람에 제한이 있었고, 해피해빗·신규 실버프렌드·스마트 병실의 전용 방침은 확보하지 못했다. 세이브더칠드런은 과거 위탁관계까지만 확인했다.
- 외부 기관 전체 서비스 목록을 완전하게 확보한 것은 아니다. 향후 내부 담당부서의 위탁·재위탁 계약 및 개인정보 처리 자산 목록과 교차 검증하여 범위를 확장한다.

**최종 판단:** 보안관리 사각지대의 존재 여부는 공개 사업 관계를 발견한 단계에서 확정할 수 없다. 내부 자산대장·계약·개인정보 처리 기록·보안진단 및 관제 이력을 대조하여 실제 누락을 판정하는 절차가 필요하다.

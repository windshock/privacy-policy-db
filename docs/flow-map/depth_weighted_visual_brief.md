# Depth-Weighted 재수탁 생태계 시각화 브리프

이 패키지는 다른 LLM/이미지 생성 모델에 전달해 **N차 재수탁 위험도 인포그래픽**을 만들기 위한 요약 자료다.

## 핵심 메시지

개인정보 위탁 관계는 단순한 1차 수탁사 목록이 아니라 다음과 같은 방향 그래프다.

```text
원청 기업 -> 수탁사 -> 재수탁사 -> 재재수탁사
```

하위 재수탁사로 갈수록 원청의 관리/감독, 감사권, 기술 검증, 사고 대응 가시성이 약해진다고 가정하면, 단순 직접 위탁 수보다 **깊이 가중 위험도(depth-weighted exposure risk)** 가 더 중요한 지표가 된다.

## 점수 모델

점수는 실제 취약점 확정이 아니라, N차로 갈수록 통제 가시성이 약해진다는 가정을 반영한 노출 위험도다.

```text
1차 수탁사: 1.0
2차 재수탁사: 1.5
3차: 2.25
4차 이상: 3.0 cap
```

동일 원청에서 같은 업체로 여러 경로가 있으면 가장 깊은 단순 경로를 사용했다.

## 주 분석 기준

보고서용 1차 결론은 **위탁만(data_outsourcing only)** 기준을 사용한다.  
`위탁 + 제3자 제공` 버전은 민감도 분석으로 포함했지만, 제3자 제공까지 넣으면 파싱 잡음도 함께 커진다.

## 위탁만 기준: 시스템 영향권 Top 10

| 순위 | 수탁/재수탁사 | 가중 점수 | 상위원청 | 직접계약 | N차 영향 |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | 카카오 | 293.50 | 132 | 74 | 104 |
| 2 | 인포뱅크 | 242.25 | 93 | 13 | 90 |
| 3 | 비즈톡 | 200.25 | 90 | 17 | 78 |
| 4 | 토스페이먼츠 | 191.75 | 78 | 30 | 64 |
| 5 | 다우기술 | 183.00 | 71 | 21 | 62 |
| 6 | KG모빌리언스 | 163.50 | 70 | 16 | 64 |
| 7 | 메가존클라우드 | 162.00 | 60 | 8 | 57 |
| 8 | 네이버 | 156.00 | 74 | 30 | 56 |
| 9 | KCB | 137.75 | 75 | 27 | 61 |
| 10 | 코스콤 | 137.00 | 53 | 3 | 51 |

## 위탁만 기준: Tail-Only Risk Top 10

직접계약 원청이 5곳 이하이면서 N차 영향권이 큰 하위 재수탁사만 따로 본 순위다. 대기업, 금융/통신 규제기관, 글로벌 SaaS/클라우드, 대형 계열사는 직접계약 수가 작게 잡혀도 제외한다.

| 순위 | 재수탁사 | 가중 점수 | 상위원청 | 직접계약 | N차 영향 | 최대 깊이 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | NITSoft | 240.25 | 91 | 1 | 90 | 8 |
| 2 | 메타엠 | 194.00 | 72 | 5 | 70 | 8 |
| 3 | 심플키 | 136.00 | 52 | 1 | 51 | 7 |
| 4 | 한맥소프트웨어 | 136.00 | 52 | 1 | 51 | 7 |
| 5 | 다이얼그로스페이스 | 133.00 | 53 | 1 | 52 | 6 |
| 6 | 라온시큐어 | 133.00 | 53 | 3 | 52 | 6 |
| 7 | 제이예스 | 133.00 | 53 | 2 | 52 | 6 |
| 8 | 짚코드 | 133.00 | 53 | 1 | 52 | 6 |
| 9 | 비즈니스온커뮤니케이션 | 131.00 | 52 | 2 | 50 | 7 |
| 10 | CJ텔레닉스 | 127.00 | 49 | 5 | 48 | 7 |

## 시각화 방향

권장 이미지는 **두 층의 대비**를 보여주는 인포그래픽이다.

1. 왼쪽: “Systemic Hubs”
   - 카카오, 인포뱅크, 비즈톡, 토스페이먼츠, 다우기술, KG모빌리언스 같은 큰 허브를 크게 표시한다.
   - 의미: 많은 원청과 직접/간접으로 연결된 시스템적 집중 지점.

2. 오른쪽: “Hidden Tail Risk”
   - NITSoft, 메타엠, 심플키, 한맥소프트웨어, 라온시큐어, 짚코드를 더 깊은 계층에 배치한다.
   - 직접계약은 1~5개뿐인데, N차 영향은 48~90개로 커지는 구조를 강조한다.

3. 중앙 또는 하단: 깊이 가중치 범례
   - 1차 1.0x, 2차 1.5x, 3차 2.25x, 4차+ 3.0x.
   - 깊어질수록 선이 얇아지는 대신 위험 색상은 강해지는 방식이 좋다.

4. 카피 메시지
   - “많이 연결된 업체 = systemic hub”
   - “깊은 곳에서 반복 등장하는 업체 = hidden tail risk”
   - “Scanned vendors are not necessarily governed vendors”

## 이미지 생성 프롬프트 예시

```text
Create a clean executive cybersecurity infographic about a Korean personal-data subcontracting ecosystem.

Show a directed layered graph: "Original Companies" on the left, then "Primary Vendors", then "Subcontractors", then "Deep Tail Vendors" on the right. Use depth risk multipliers: 1st tier 1.0x, 2nd tier 1.5x, 3rd tier 2.25x, 4th+ tier 3.0x.

The main story: large systemic hubs are visible, but hidden tail vendors become risky because they affect many upstream companies through deeper subcontracting paths.

Include two ranking panels:
Systemic Hubs: Kakao 293.50, Infobank 242.25, Biztalk 200.25, Toss Payments 191.75, Daou Tech 183.00, KG Mobilians 163.50.
Hidden Tail Risk: NITSoft 240.25, MetaM 194.00, SimpleKey 136.00, Hanmac Software 136.00, RaonSecure 133.00, Zipcode 133.00.

Use a restrained enterprise security style, dark text on light background, red/orange accent for increasing depth risk, blue/gray for normal links, no cartoon style, no fake logos, no photorealistic people. Make it suitable for a board-level security report.
```

## 포함 파일

- `depth_weighted_risk_report.md`: 사람이 읽기 쉬운 상세 결과.
- `depth_weighted_risk.json`: 전체 산출 데이터.
- `analyze_depth_weighted_risk.js`: 산출 스크립트.
- `n_tier_ecosystem_final_report.md`: 기존 N차 재수탁 생태계 요약.
- `network_map_sector.html`: 기존 네트워크 맵 시각화 산출물.

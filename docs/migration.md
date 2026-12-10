# 분리 기록

- 원본: `/Users/1004276/Downloads/intranetDomain`
- 원본 커밋: `edcc911` (복사 시점의 HEAD; 작업트리의 미커밋 변경도 복사된 파일에 반영됨)
- 분리 방법: 원본 파일 복사. DetonGap 원본은 삭제·이동하지 않았다.
- 복사 범위: `docs/flow-map/` 전체, 루트 `scripts/` 중 `domain/`, `email/`, `shortlink/` 제외, `data/domain-resolution/` 중 `emails.json` 제외, 관련 문서와 시각화 ZIP, SK플래닛 수동 조사 보고서.
- DetonGap 유지: `emails.json`, 태그, 앱, DNS 정본 및 원본 수집/분석 자료는 원래 경로 그대로 남아 있다.
- Git 이력: 원본 Git 저장소에 보존된다. 새 프로젝트는 원본 전체 `.git`을 복사하지 않았다. 필요하면 원본에서 `git log -- docs/flow-map scripts data/domain-resolution/policies`로 조사한다.
- 원본 파일의 `data/domain-resolution/`와 `docs/flow-map/` 경로를 보존해 기존 생성기 상대경로를 유지했다.
- 복사된 레거시 수집 스크립트의 원본 절대경로는 새 프로젝트 경로로 일괄 변경했다. 새 수집 실행 전 목적 파일과 대상 URL을 확인한다.
- 새 프로젝트에서 위험도 JSON과 주요 HTML을 현재 복사된 `parsed_all_policies_v3.json` 기준으로 재생성했다. 복사 당시 이전 산출물은 원본 레포 및 ZIP에 남아 있다.
- 주의: 수집 원문과 중간 산출물에는 연락처·개인정보 또는 내부 조사 메모가 포함될 수 있으므로 공개 게시 전 개별 검토가 필요하다.

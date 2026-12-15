# DFIRtx 클러스터 수집

수집·렌더링 탐색·과거 버전 수집처럼 브라우저와 디스크를 쓰는 작업은 DFIRtx dev 클러스터에서 돌린다. 맥에는 커밋 대상(메타·텍스트·표)만 둔다.

## 구성

| 자원 | 내용 |
|---|---|
| 네임스페이스 | `ppdb-collect` |
| 저장소 | PV `ppdb-data-pv` → NFS `172.21.116.249:/DFIRtx_masterEtcd_dev01_n01_270828/ppdb`, PVC `ppdb-data`(RWX, Retain) |
| NAS 구조 | `/data/repo`(공개 저장소 체크아웃, 번들 `raw/` 포함), `/data/db/policy.sqlite`(마지막 빌드), `/data/runs/history.log` |
| 자산 찾기 결과 | NAS `/data/assets-private/`(클러스터 실행분: `app_targets.json`, Play 캐시 `play-cache.jsonl`). 맥 `data/assets-private/`에는 결과 JSON(`assets`·`guess`·`search`·`bands`·`whois-cache` 등, 수 MB)만 둔다. HTTP 캐시는 2026-12-15에 맥에서 지웠다(776MB, 다시 받을 수 있는 사본) |
| 앱(APK) | NAS `/data/apks/<패키지>/`(받은 APK), `/data/tools/apkeep`. 결과 `/data/assets-private/apk_hosts.json`만 맥으로 가져온다 |
| 동기화 파드 | Deployment `ppdb-shell`(python:3.12-slim, dev06). 맥 ↔ NAS 파일 이동용 |
| 작업 | `job-template.yaml`로 일회성 Job, `30-cronjob.yaml`의 `ppdb-weekly`(매주 월 03:00 KST) |
| 이미지 | `mcr.microsoft.com/playwright/python:v1.58.0-noble`. 시작할 때 `git`, `poppler-utils`, `playwright==1.58.0`, `duckduckgo_search`를 설치한다 |

`run.sh`가 진입점이다. NAS 체크아웃을 원격 브랜치로 맞추고(동기화 전 NAS 수정본은 보존), SQLite는 파드 로컬 디스크에서 빌드한 뒤 결과만 NAS로 복사한다. NFS 위의 SQLite는 잠금이 불안정해 쓰지 않는다. `PPDB_CMD`에는 `ppdb` 하위 명령을 ` && `로 여러 개 이을 수 있다.

## 사용

```sh
export KUBECONFIG=~/.kube/dfirtx-dev.yaml
# 처음 한 번
kubectl apply -f deploy/k8s/00-namespace.yaml -f deploy/k8s/10-storage.yaml -f deploy/k8s/20-shell.yaml
# 일회성 작업 (예: 새 시드의 렌더링 탐색 후 수집)
sed "s/__NAME__/seeds/; s|__CMD__|discover --render --unchecked \&\& collect --via footer_link --status active --skip-collected --no-screenshot|; s|__REF__|main|g" \
  deploy/k8s/job-template.yaml | kubectl apply -f -
kubectl -n ppdb-collect logs -f job/ppdb-seeds
# 작업이 끝나면 클러스터가 수집 기록을 그 브랜치(__REF__)에 직접 커밋·푸시한다. 맥에서는 받기만 한다.
git pull && python3 -m ppdb build
# (예전 방식) 푸시 없이 NAS에서 맥으로 가져오기: deploy/k8s/sync.sh
# 정기 수집
kubectl apply -f deploy/k8s/30-cronjob.yaml
```

## 운영 원칙

- 수집 기록(`data/captures`, `data/discovery/*.jsonl`)의 작성자는 클러스터다. 맥에서 같은 파일에 손으로 덧붙이지 않는다.
- 클러스터 작업은 끝에 `data/captures`·`data/discovery` 변경을 커밋해 `__REF__` 브랜치로 푸시한다(작성자 `ppdb-collect`). 쓰기 권한은 이 저장소 전용 배포 키(GitHub Deploy key "ppdb-collect cluster", read-write)이고, 비공개 키는 클러스터 Secret `ppdb-git-deploy-key`에만 있다. 키를 회수하려면 GitHub 저장소 설정의 Deploy keys에서 지우고 Secret을 삭제한다. 푸시를 끄려면 Job의 `PPDB_PUSH`를 `0`으로 둔다.
- 푸시는 443번 포트(`ssh.github.com`)로 하고, GitHub 호스트 키를 `run.sh`에 고정했다. 푸시가 세 번 실패하면 커밋을 풀고 파일은 NAS에 남긴 채 작업을 실패로 끝낸다.
- 페이지마다 별도 작업 프로세스(`ppdb.worker`)에서 브라우저를 띄우고, 제한 시간(렌더링 90초, 캡처 180초)을 넘기면 프로세스 그룹째 끊는다. 스크립트가 무한 루프를 도는 페이지 때문에 전체 작업이 멈추는 일을 막는다.
- 맥은 디스크가 빠듯하다(2026-12-15 여유 약 4GB). 큰 원시 자료와 캐시(수집 `raw/`, Play·HTTP 캐시, APK)는 NAS에만 두고, 맥에는 커밋 대상과 작은 결과 파일만 가져온다. `data/db/policy.sqlite`(약 120MB)는 `ppdb build`로 다시 만들 수 있다. WHOIS가 필요한 `assets-bands`만 맥에서 돈다(43번 포트가 클러스터에서 막힘).
- 차단(403)·캡차·로그인 요구는 우회하지 않고 실패로 기록한다.
- dev06의 메모리 요청이 85% 수준이라 작업 파드는 노드를 고정하지 않는다(요청 1GiB, 한도 3GiB).
- `kubectl cp` 업로드는 2MB 파일과 75MB 묶음에서 해시가 일치했다(2026-12-14). 큰 파일을 `kubectl exec -i` 표준입력으로 보내지 않는다.

## Ego Lite

Ego Lite는 macOS·Windows 데스크톱 브라우저라 화면이 없는 리눅스 클러스터에서는 돌릴 수 없다. 자동 수집이 실패한 사이트를 사람과 함께 처리할 때 맥에 설치해 쓴다. 맥 디스크 여유가 적으므로 필요한 시점에 설치한다.

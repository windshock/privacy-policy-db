#!/usr/bin/env bash
# 클러스터 수집 파드의 진입점. NAS(/data)에 저장소를 두고, SQLite는 파드 로컬 디스크에서 만든 뒤 결과만 NAS로 복사한다.
# 환경변수: PPDB_REF(브랜치, 기본 main), PPDB_CMD(ppdb 하위 명령, ' && '로 여러 개를 이을 수 있음)
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null && apt-get install -y -qq git poppler-utils >/dev/null
pip install -q --break-system-packages "playwright==1.58.0" "duckduckgo_search==8.1.1" >/dev/null 2>&1 \
  || pip install -q "playwright==1.58.0" "duckduckgo_search==8.1.1"
REF="${PPDB_REF:-main}"
cd /data
[ -d repo/.git ] || git clone -q https://github.com/windshock/privacy-policy-db.git repo
cd repo

# NAS가 수집 기록의 작성자다. 아직 맥으로 동기화·커밋되지 않은 수정본을 checkout 전에 보관했다가 되살린다.
rm -rf /tmp/keep && mkdir -p /tmp/keep/x
git ls-files -m data/captures data/discovery | while IFS= read -r f; do [ -e "$f" ] && printf "%s\n" "$f"; done > /tmp/keep/list || true
if [ -s /tmp/keep/list ]; then tar -cf /tmp/keep/m.tar -T /tmp/keep/list; fi
git fetch -q origin "$REF"
git checkout -q -f -B "$REF" "origin/$REF"   # 새 번들(추적 안 됨)과 raw/는 그대로 남는다
if [ -s /tmp/keep/list ]; then
  tar -xf /tmp/keep/m.tar -C /tmp/keep/x
  python3 deploy/k8s/restore_nas_edits.py /tmp/keep/x
fi

DB=/tmp/policy.sqlite
python3 -m ppdb --db "$DB" build
# 각 명령 뒤에 DB를 다시 빌드해 다음 명령이 결과를 보게 한다.
IFS=$'\n' read -r -d '' -a CMDS < <(printf '%s' "${PPDB_CMD}" | sed 's/ && /\n/g'; printf '\0') || true
for c in "${CMDS[@]}"; do
  echo ">>> ppdb $c"
  eval "python3 -m ppdb --db $DB $c"
  python3 -m ppdb --db "$DB" build >/dev/null
done
python3 -m ppdb dedupe-bundles   # 맥과 같은 규칙으로 중복 내용을 원본에 연결해 meta.json을 맞춘다
python3 -m ppdb --db "$DB" build
mkdir -p /data/db /data/runs
cp "$DB" /data/db/policy.sqlite
echo "$(date -u +%FT%TZ) ref=$REF cmd=${PPDB_CMD}" >> /data/runs/history.log

# 수집 기록을 저장소에 바로 커밋·푸시한다(배포 키 Secret `ppdb-git-deploy-key`, 이 저장소에만 쓰기 권한).
# raw/는 .gitignore라 올라가지 않는다. 푸시에 실패하면 커밋을 풀어 파일만 남긴다(다음 실행의 checkout이 지우지 않게).
if [ "${PPDB_PUSH:-0}" = 1 ] && [ -f /etc/ppdb-git/id_ed25519 ]; then
  apt-get install -y -qq openssh-client >/dev/null
  mkdir -p ~/.ssh && chmod 700 ~/.ssh
  install -m 600 /etc/ppdb-git/id_ed25519 ~/.ssh/ppdb_deploy
  # GitHub 공개 호스트 키(api.github.com/meta와 대조, 2026-12-14). 22번이 막힌 망을 위해 443번(ssh.github.com)을 쓴다.
  echo "[ssh.github.com]:443 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl" > ~/.ssh/known_hosts
  export GIT_SSH_COMMAND="ssh -i ~/.ssh/ppdb_deploy -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -p 443"
  PUSH_URL="git@ssh.github.com:windshock/privacy-policy-db.git"
  git config user.name "ppdb-collect"
  git config user.email "ppdb-collect@users.noreply.github.com"
  git add -A data/captures data/discovery
  if git diff --cached --quiet; then
    echo ">>> push: 바뀐 수집 기록 없음"
  else
    n=$(git diff --cached --name-only | grep -c '/meta.json$' || true)
    git commit -q -m "Collect $(date -u +%F): ${n} bundle meta changes (ref=$REF)" -m "cmd: ${PPDB_CMD}" -m "Committed by the ppdb-collect cluster job."
    pushed=0
    for i in 1 2 3; do
      if git pull -q --rebase origin "$REF" && git push -q "$PUSH_URL" "HEAD:$REF"; then pushed=1; break; fi
      git rebase --abort 2>/dev/null || true
      sleep 15
    done
    if [ "$pushed" = 1 ]; then
      echo ">>> push: $(git rev-parse --short HEAD) -> $REF"
      echo "$(date -u +%FT%TZ) pushed $(git rev-parse --short HEAD) ref=$REF" >> /data/runs/history.log
    else
      git reset -q "origin/$REF"
      echo ">>> push 실패: 커밋을 풀고 파일은 NAS에 남겼다" >&2
      exit 1
    fi
  fi
fi

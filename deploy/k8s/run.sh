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

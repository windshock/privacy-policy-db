#!/usr/bin/env bash
# 클러스터 수집 파드의 진입점. NAS(/data)에 저장소를 두고, SQLite는 파드 로컬 디스크에서 만든 뒤 결과만 NAS로 복사한다.
# 환경변수: PPDB_REF(브랜치, 기본 main), PPDB_CMD(ppdb 하위 명령, 예: "collect --via manual --skip-collected")
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null && apt-get install -y -qq git poppler-utils >/dev/null
pip install -q --break-system-packages "playwright==1.58.0" "duckduckgo_search==8.1.1" >/dev/null 2>&1 \
  || pip install -q "playwright==1.58.0" "duckduckgo_search==8.1.1"
REF="${PPDB_REF:-main}"
cd /data
[ -d repo/.git ] || git clone -q https://github.com/windshock/privacy-policy-db.git repo
cd repo
git fetch -q origin "$REF"
git checkout -q -B "$REF" "origin/$REF"   # 커밋된 파일만 원격과 맞춘다. 새 번들(추적 안 됨)과 raw/는 그대로 둔다
DB=/tmp/policy.sqlite
python3 -m ppdb --db "$DB" build
eval "python3 -m ppdb --db $DB ${PPDB_CMD}"
python3 -m ppdb --db "$DB" build
mkdir -p /data/db /data/runs
cp "$DB" /data/db/policy.sqlite
echo "$(date -u +%FT%TZ) ref=$REF cmd=${PPDB_CMD}" >> /data/runs/history.log

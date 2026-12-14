#!/usr/bin/env bash
# NAS(클러스터)의 수집 결과를 맥으로 가져온다. 커밋 대상(meta.json, text.txt, tables.json)과 탐색 기록만 옮기고 raw/는 NAS에 둔다.
# 수집 기록(data/discovery/*.jsonl, data/captures)은 클러스터가 쓰고 맥은 읽기만 한다.
set -euo pipefail
export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/dfirtx-dev.yaml}"
cd "$(dirname "$0")/../.."
POD=$(kubectl -n ppdb-collect get pod -l app=ppdb-shell -o jsonpath='{.items[0].metadata.name}')
REMOTE=/data/repo
ls data/captures > /tmp/ppdb-local-bundles.txt
kubectl -n ppdb-collect exec "$POD" -- ls "$REMOTE/data/captures" > /tmp/ppdb-remote-bundles.txt
NEW=$(comm -13 <(sort /tmp/ppdb-local-bundles.txt) <(sort /tmp/ppdb-remote-bundles.txt) || true)
# retable 등으로 바뀐 기존 번들도 meta.json 해시로 찾는다
CHANGED=$(kubectl -n ppdb-collect exec "$POD" -- sh -c "cd $REMOTE/data/captures && sha256sum */meta.json" \
  | sort -k2 | join -1 2 -2 2 - <(cd data/captures && sha256sum */meta.json 2>/dev/null | sort -k2) \
  | awk '$2 != $3 {print $1}' | cut -d/ -f1 || true)
LIST=$(printf '%s\n%s\n' "$NEW" "$CHANGED" | grep -v '^$' | sort -u || true)
echo "new bundles: $(printf '%s\n' "$NEW" | grep -c . || true), changed: $(printf '%s\n' "$CHANGED" | grep -c . || true)"
if [ -n "$LIST" ]; then
  FILES=$(for b in $LIST; do printf 'data/captures/%s/meta.json data/captures/%s/text.txt data/captures/%s/tables.json ' "$b" "$b" "$b"; done)
  kubectl -n ppdb-collect exec "$POD" -- sh -c "cd $REMOTE && tar -czf - --ignore-failed-read $FILES 2>/dev/null" | tar -xzf -
fi
kubectl -n ppdb-collect exec "$POD" -- sh -c "cd $REMOTE && tar -czf - data/discovery" | tar -xzf -
python3 -m ppdb dedupe-bundles   # 내용이 같은 재수집 번들은 text/tables 대신 원본을 가리킨다(저장소 크기 억제)
echo "synced; run: python3 -m ppdb build"

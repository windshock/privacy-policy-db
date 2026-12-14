"""run.sh 보조: checkout 전에 보관한 NAS 수정본을 되살린다.

- data/discovery/*.jsonl: 원격 줄 + NAS에만 있던 줄(순서 유지). 추가 전용 기록이라 합집합이 안전하다.
- data/captures/*: NAS 수정본(retable 등)을 그대로 되살린다. 번들의 작성자는 NAS다.
"""
import shutil
import sys
from pathlib import Path

keep = Path(sys.argv[1])
for f in keep.rglob("*"):
    if not f.is_file():
        continue
    dst = Path(f.relative_to(keep))
    if dst.suffix == ".jsonl":
        remote = dst.read_text(encoding="utf-8").splitlines() if dst.exists() else []
        seen = set(remote)
        extra = [line for line in f.read_text(encoding="utf-8").splitlines() if line and line not in seen]
        dst.write_text("\n".join(remote + extra) + "\n", encoding="utf-8")
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dst)

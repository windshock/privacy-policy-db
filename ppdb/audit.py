"""1단계 실사: 원문·레거시 레코드 대응표, 출처·수집일 현황, 문서 품질, 레거시 스크립트 의존성."""
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

from . import VERSION
from .names import canonical_name
from .rawtext import effective_candidates, judge, load_overrides, parse_header, source_url
from .util import ROOT, git_blob_sha1, rel, sha256_bytes

POLICY_PREFIX = "data/domain-resolution/policies"


def origin_provenance(origin_repo: Path) -> dict:
    """원본 레포에서 원문 파일별 blob과 최초 추가 커밋을 읽는다."""
    git = ["git", "-C", str(origin_repo), "-c", "core.quotepath=off"]
    head = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    tree = subprocess.run(git + ["ls-tree", "-r", "-z", "HEAD", "--", POLICY_PREFIX],
                          capture_output=True, check=True).stdout.decode("utf-8")
    blobs = {}
    for entry in filter(None, tree.split("\0")):
        meta, path = entry.split("\t", 1)
        blobs[path] = meta.split()[2]
    log = subprocess.run(git + ["log", "--reverse", "--diff-filter=A", "--format=\x01%H\t%cI", "--name-only", "-z",
                                "--", POLICY_PREFIX], capture_output=True, check=True).stdout.decode("utf-8")
    added = {}
    for chunk in filter(None, log.split("\x01")):
        # -z 출력에서 커밋 헤더는 "\x01<hash>\t<date>\0\n" 다음에 NUL로 구분된 경로가 온다.
        first, _, rest = chunk.partition("\0")
        commit, date = first.split("\t")
        for path in filter(None, (p.strip("\n") for p in rest.split("\0"))):
            added.setdefault(path, (commit, date))
    files = {}
    for path, blob in sorted(blobs.items()):
        commit, date = added.get(path, (None, None))
        files[path] = {"blob": blob, "added_commit": commit, "added_at": date}
    try:  # 공개 저장소에 로컬 절대경로를 남기지 않는다
        origin_label = Path(os.path.relpath(origin_repo.resolve(), ROOT)).as_posix()
    except ValueError:
        origin_label = origin_repo.name
    return {"origin_repo": origin_label, "head_commit": head, "path_prefix": POLICY_PREFIX,
            "note": "added_at은 원본 레포 최초 커밋 시각이며 실제 수집일의 상한이다.", "files": files}


def scan_scripts(root: Path):
    """레거시 스크립트의 입력·출력 파일 참조와 절대경로를 정적으로 찾는다(실행하지 않는다)."""
    literal = re.compile(r"""['"`]([^'"`\n]{1,200}\.(?:json|jsonl|txt|csv|html|md|log))['"`]""")
    absolute = re.compile(r"""['"`](/(?:Users|home|tmp|var)/[^'"`\n]+)['"`]""")
    writes = re.compile(r"writeFileSync|appendFileSync|open\([^)]*['\"][wa]")
    rows = []
    for path in sorted(list(root.glob("scripts/*.js")) + list(root.glob("scripts/*.py")) +
                       list(root.glob("docs/flow-map/*.py")) + list(root.glob("data/domain-resolution/*.py")) +
                       list(root.glob("data/domain-resolution/*.js"))):
        text = path.read_text(encoding="utf-8", errors="replace")
        rows.append({
            "script": rel(path, root),
            "file_refs": sorted(set(literal.findall(text))),
            "absolute_paths": sorted(set(absolute.findall(text))),
            "writes_files": bool(writes.search(text)),
            "network": bool(re.search(r"playwright|requests\.|https?\.get|fetch\(|DDGS|urllib", text)),
        })
    return rows


def run_audit(root: Path = ROOT, legacy_json: Path = None, policies_dir: Path = None,
              origin_repo: Path = None, provenance_out: Path = None):
    legacy_json = legacy_json or root / "docs/flow-map/parsed_all_policies_v3.json"
    policies_dir = policies_dir or root / POLICY_PREFIX
    raw = legacy_json.read_bytes()
    records = json.loads(raw)

    provenance = None
    if origin_repo and (origin_repo / ".git").exists():
        provenance = origin_provenance(origin_repo)
        if provenance_out:
            provenance_out.parent.mkdir(parents=True, exist_ok=True)
            provenance_out.write_text(json.dumps(provenance, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    elif provenance_out and provenance_out.exists():
        provenance = json.loads(provenance_out.read_text(encoding="utf-8"))

    overrides = load_overrides(root / "data/legacy/quality_overrides.jsonl")
    all_files = sorted(p.name for p in policies_dir.iterdir() if p.is_file())
    txt_files = [f for f in all_files if f.endswith(".txt")]
    files = {}
    for name in txt_files:
        data = (policies_dir / name).read_bytes()
        text = data.decode("utf-8")
        header = parse_header(text)
        url, url_basis = source_url(header)
        quality, basis = judge(text, sha256_bytes(data), overrides)
        prov = (provenance or {}).get("files", {}).get(f"{POLICY_PREFIX}/{name}")
        files[name] = {
            "sha256": sha256_bytes(data), "bytes": len(data), "url": url, "url_basis": url_basis,
            "header_domain": header.get("domain"), "doc_quality": quality, "quality_basis": basis,
            "effective_candidates": [d for d, _ in effective_candidates(text)][:5],
            "origin_blob_match": bool(prov and prov["blob"] == git_blob_sha1(data)),
            "collected_before": prov["added_at"] if prov and prov["blob"] == git_blob_sha1(data) else None,
        }

    src_counter = Counter(r.get("source_file") for r in records)
    name_counter = Counter(r.get("company_name") for r in records)
    used = set(src_counter)
    rec_rows, kinds = [], Counter()
    for idx, r in enumerate(records):
        sf = r.get("source_file") or ""
        if sf in files:
            kind = "raw_file"
        elif sf.startswith("ground_truth"):
            kind = "manual_entry"
        else:
            kind = "missing_file"
        kinds[kind] += 1
        rec_rows.append({"idx": idx, "company_name": r.get("company_name"), "source_file": sf, "source_kind": kind,
                         "outsourcing": len(r.get("data_outsourcing") or []),
                         "third_party": len(r.get("third_party_provision") or [])})

    tasks = Counter()
    for r in records:
        for item in r.get("data_outsourcing") or []:
            t = item.get("task")
            tasks["(none)" if not t else t] += 1  # None과 빈 문자열 모두 기재 없음
    task_summary = {"위탁 업무 (자동추출)": tasks.get("위탁 업무 (자동추출)", 0), "재위탁": tasks.get("재위탁", 0),
                    "(none)": tasks.get("(none)", 0),
                    "other": sum(v for k, v in tasks.items() if k not in ("위탁 업무 (자동추출)", "재위탁", "(none)"))}

    out_items = sum(row["outsourcing"] for row in rec_rows)
    tp_items = sum(row["third_party"] for row in rec_rows)
    result = {
        "tool": f"ppdb {VERSION} audit",
        "inputs": {"legacy_json": rel(legacy_json, root), "legacy_json_sha256": sha256_bytes(raw),
                   "policies_dir": rel(policies_dir, root),
                   "origin_head_commit": provenance["head_commit"] if provenance else None},
        "counts": {
            "files_total": len(all_files), "txt_files": len(txt_files),
            "non_txt_files": [f for f in all_files if not f.endswith(".txt")],
            "records": len(records), "outsourcing_items": out_items, "third_party_items": tp_items,
            "records_by_source_kind": dict(kinds),
            "records_without_items": sum(1 for row in rec_rows if row["outsourcing"] + row["third_party"] == 0),
            "outsourcing_task_values": task_summary,
            "files_with_url": sum(1 for f in files.values() if f["url"]),
            "url_basis": dict(Counter(f["url_basis"] for f in files.values())),
            "doc_quality": dict(Counter(f["doc_quality"] for f in files.values())),
            "files_with_effective_candidate": sum(1 for f in files.values() if f["effective_candidates"]),
            "files_with_collected_before": sum(1 for f in files.values() if f["collected_before"]),
            "legacy_1054_records": "not_reproducible: 원본 레포 git 이력은 단일 커밋이고, 1,054개 단계 레코드 목록 파일이 남아 있지 않다",
        },
        "lists": {
            "duplicate_manual_labels": {k: v for k, v in src_counter.items() if v > 1 and k not in files},
            "records_without_raw_file": [row for row in rec_rows if row["source_kind"] != "raw_file"],
            "files_without_record": sorted(set(txt_files) - used),
            "duplicate_source_file": {k: v for k, v in src_counter.items() if v > 1 and k in files},
            "duplicate_company_name": {k: v for k, v in name_counter.items() if v > 1},
            "low_quality_files": sorted((n, f["doc_quality"], f["quality_basis"]) for n, f in files.items()
                                        if f["doc_quality"] != "policy"),
            "empty_canonical_company": [row["company_name"] for row in rec_rows if not canonical_name(row["company_name"])],
        },
        "files": files,
        "scripts": scan_scripts(root),
    }
    return result


def render_markdown(result: dict, date: str) -> str:
    c, lists = result["counts"], result["lists"]
    gt = Counter(r["source_kind"] for r in lists["records_without_raw_file"])
    scripts = result["scripts"]
    lines = [
        f"# 기준선 실사 ({date})", "",
        f"생성: `python3 -m ppdb audit --date {date}` ({result['tool']}). 숫자의 정본은 같은 이름의 JSON이다.", "",
        f"- 입력: `{result['inputs']['legacy_json']}` (sha256 `{result['inputs']['legacy_json_sha256'][:12]}`), "
        f"원본 레포 HEAD `{(result['inputs']['origin_head_commit'] or 'unknown')[:7]}`", "",
        "## 원문과 레코드", "",
        "| 항목 | 값 |", "|---|---|",
        f"| 원문 폴더 파일 | {c['files_total']} (`.txt` {c['txt_files']}, 그 외 {', '.join(c['non_txt_files']) or '-'}) |",
        f"| 레거시 레코드 | {c['records']} |",
        f"| 위탁 후보 / 제3자 제공 후보 | {c['outsourcing_items']} / {c['third_party_items']} |",
        f"| 원문 있는 레코드 | {c['records_by_source_kind'].get('raw_file', 0)} |",
        f"| 수동 입력 레코드(`ground_truth*`) | {gt.get('manual_entry', 0)} |",
        f"| 원문 파일이 없는 레코드 | {gt.get('missing_file', 0)} |",
        f"| 레코드가 없는 원문 | {len(lists['files_without_record'])} |",
        f"| 중복 `source_file` | {len(lists['duplicate_source_file'])} |",
        f"| 중복 회사명 | {len(lists['duplicate_company_name'])} |",
        f"| 추출 결과가 빈 레코드 | {c['records_without_items']} |",
        f"| 과거 1,054개 레코드 | {c['legacy_1054_records']} |", "",
        "위탁 `task` 값: " + ", ".join(f"`{k}` {v}" for k, v in c["outsourcing_task_values"].items()) + ".", "",
        "## 출처와 시점", "",
        f"- 출처 URL이 있는 원문: {c['files_with_url']} / {c['txt_files']} (근거별: "
        + ", ".join(f"`{k}` {v}" for k, v in sorted(c["url_basis"].items())) + "). "
        "`header_redirect`는 검색 그라운딩 리디렉트 주소라 원 출처로 쓰지 않는다.",
        f"- 수집일 상한(원본 레포 최초 커밋, 내용 일치 확인): {c['files_with_collected_before']} / {c['txt_files']}",
        f"- 시행일 후보 문구가 있는 원문: {c['files_with_effective_candidate']} / {c['txt_files']} (확정값 아님)", "",
        "## 문서 품질 (휴리스틱)", "",
        ", ".join(f"`{k}` {v}" for k, v in sorted(c["doc_quality"].items())) + ". "
        "`policy` 판정도 페이지 잡음이 섞일 수 있다. `wrong_company`와 `policy_with_noise`는 수동 판정으로만 붙인다.", "",
        "| 원문 | 판정 | 근거 |", "|---|---|---|",
        *[f"| {n} | {q} | {b} |" for n, q, b in lists["low_quality_files"]], "",
        "## 원문 없는 레코드", "",
        "| idx | 회사명 | source_file | 구분 |", "|---|---|---|---|",
        *[f"| {r['idx']} | {r['company_name']} | {r['source_file']} | {r['source_kind']} |"
          for r in lists["records_without_raw_file"]], "",
        "## 레코드가 없는 원문", "", *[f"- {n}" for n in lists["files_without_record"]], "",
        "## 중복", "",
        "- `source_file`: " + ", ".join(f"{k} ×{v}" for k, v in lists["duplicate_source_file"].items()),
        "- 회사명: " + ", ".join(f"{k} ×{v}" for k, v in lists["duplicate_company_name"].items()), "",
        "## 레거시 스크립트 (정적 스캔)", "",
        f"{len(scripts)}개 중 네트워크 사용 {sum(s['network'] for s in scripts)}개, 파일 쓰기 {sum(s['writes_files'] for s in scripts)}개, "
        f"절대경로 포함 {sum(bool(s['absolute_paths']) for s in scripts)}개. 스크립트별 입력·출력 참조는 JSON의 `scripts`에 있다.", "",
        *[f"- `{s['script']}`: {', '.join(s['absolute_paths'])}" for s in scripts if s["absolute_paths"]], "",
    ]
    return "\n".join(lines)

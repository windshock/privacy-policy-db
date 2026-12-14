"""레거시 parsed_all_policies_v3.json을 candidate 주장으로 일회성 이관한다.

이관 규칙은 PLAN.md "레거시 이관 규칙"을 따른다. 모든 ID는 입력에서 결정적으로 만들어지므로
같은 입력을 다시 적재해도 행이 늘지 않는다(INSERT OR IGNORE).
"""
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import VERSION
from .names import ALIASES, canonical_name
from .rawtext import effective_date, judge, load_overrides, parse_header, source_url
from .util import ROOT, dumps, git_blob_sha1, rel, sha256_bytes, stable_id

PLACEHOLDER_TASK = "위탁 업무 (자동추출)"
PLACEHOLDER_PURPOSE = "제3자 제공 (자동추출)"
SUB_OUTSOURCING_TASK = "재위탁"
LOCATOR = "legacy-name-locator-v2"
OBSERVATION_KEYS = ("domain", "dns_status", "zombie")


def ensure_org(conn, raw_name: str, source: str):
    canon = canonical_name(raw_name)
    if not canon:
        return None
    org_id = f"org:{canon}"
    conn.execute("INSERT OR IGNORE INTO organization (org_id, canonical_name) VALUES (?, ?)", (org_id, canon))
    alias = str(raw_name).strip()
    if alias:
        conn.execute("INSERT OR IGNORE INTO org_alias (alias, org_id, status, source) VALUES (?, ?, 'accepted', ?)",
                     (alias, org_id, source))
    return org_id


def name_variants(raw_name: str):
    """원문에서 찾을 이름 표기: 원래 표기, 정규화 표기, 같은 표준명으로 모이는 별칭 키."""
    canon = canonical_name(raw_name)
    variants = [str(raw_name).strip(), canon] + sorted(k for k, v in ALIASES.items() if v == canon)
    return [v for i, v in enumerate(variants) if v and v not in variants[:i]]


SECTION_MARKERS = {"outsourcing": re.compile(r"위탁"), "sub_outsourcing": re.compile(r"재\s*위탁|재수탁"),
                   "third_party_provision": re.compile(r"제\s*3\s*자")}


def _section_score(text: str, pos: int, kind: str):
    """pos 앞 3,000자 안에서 해당 유형 표지가 다른 유형 표지보다 뒤에 있으면 그 구간으로 본다."""
    window = text[max(0, pos - 3000):pos]
    last = {k: max((m.end() for m in rx.finditer(window)), default=-1) for k, rx in SECTION_MARKERS.items()}
    own = last["outsourcing"] if kind == "sub_outsourcing" and last["sub_outsourcing"] < 0 else last[kind]
    others = [v for k, v in last.items() if k != kind and not (kind == "sub_outsourcing" and k == "outsourcing")]
    return own >= 0 and own > max(others, default=-1)


def locate(text: str, names, kind: str = None):
    """원문에서 상대 이름을 찾는다. (status, start, end, quote)

    이름이 여러 번 나오면 status는 ambiguous이고, 주장 유형과 같은 구간(위탁/제3자 제공)에 있는
    첫 위치를 고른다. 구간을 판별하지 못하면 첫 위치를 쓴다.
    """
    hits, covered = [], set()
    for name in sorted(names, key=len, reverse=True):
        start = text.find(name)
        while start >= 0:
            if start not in covered:
                hits.append((start, start + len(name)))
                covered.update(range(start, start + len(name)))
            start = text.find(name, start + 1)
    if not hits:
        return "not_found", None, None, None
    hits.sort()
    chosen = next((h for h in hits if kind and _section_score(text, h[0], kind)), hits[0])
    start, end = chosen
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    line = text[line_start: line_end if line_end >= 0 else len(text)].strip()
    return ("exact" if len(hits) == 1 else "ambiguous"), start, end, line[:300]


def outsourcing_fields(item: dict):
    """(kind, task, task_status, purpose)"""
    task, purpose = item.get("task"), item.get("purpose")
    if task == SUB_OUTSOURCING_TASK:
        return "sub_outsourcing", None, "placeholder", purpose
    if task == PLACEHOLDER_TASK:
        return "outsourcing", None, "placeholder", purpose
    if task:
        return "outsourcing", task, "present", purpose
    return "outsourcing", None, ("present" if purpose else "missing"), purpose


def third_party_fields(item: dict):
    purpose = item.get("purpose")
    if not purpose or purpose == PLACEHOLDER_PURPOSE:
        return "third_party_provision", None, ("placeholder" if purpose else "missing"), None
    return "third_party_provision", None, "present", purpose


def load_provenance(path: Path):
    if path and path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("files", {}), data.get("origin_repo")
    return {}, None


def import_legacy(conn, json_path: Path, policies_dir: Path, provenance_path: Path = None, root: Path = ROOT,
                  overrides_path: Path = None):
    raw = json_path.read_bytes()
    input_sha = sha256_bytes(raw)
    records = json.loads(raw)
    run_id = f"legacy:{input_sha[:12]}"
    provenance, origin_repo = load_provenance(provenance_path)
    overrides = load_overrides(overrides_path)
    counts = Counter()
    docs = {}

    def capture_for(org_id, source_file):
        path = policies_dir / source_file
        if source_file not in docs:
            data = path.read_bytes()
            text = data.decode("utf-8")
            sha = sha256_bytes(data)
            quality, basis = judge(text, sha, overrides)
            conn.execute("INSERT OR IGNORE INTO document (sha256, raw_path, bytes, doc_quality, quality_basis) "
                         "VALUES (?, ?, ?, ?, ?)", (sha, rel(path, root), len(data), quality, basis))
            docs[source_file] = (sha, text, data)
        sha, text, data = docs[source_file]
        url, url_basis = source_url(parse_header(text))
        prov = provenance.get(f"{rel(policies_dir, root)}/{source_file}")
        if prov and prov.get("added_at") and prov["blob"] == git_blob_sha1(data):
            collected = (prov["added_at"], "upper_bound",
                         f"origin {Path(origin_repo or '').name or 'repo'}@{prov['added_commit'][:7]} 최초 커밋, blob 일치")
        else:
            collected = (None, "unknown", "원본 레포 이력 없음 또는 내용 불일치")
        effective, effective_basis = effective_date(text, collected[0])
        capture_id = stable_id("cap", "legacy", sha, org_id, source_file)
        conn.execute(
            "INSERT OR IGNORE INTO capture (capture_id, sha256, org_id, method, collector_version, status, source_url, "
            "url_basis, collected_at, collected_at_kind, collected_at_basis, effective_at, effective_at_basis) "
            "VALUES (?, ?, ?, 'legacy', NULL, 'ok', ?, ?, ?, ?, ?, ?, ?)",
            (capture_id, sha, org_id, url, url_basis, *collected, effective, effective_basis or "no_date_phrase"))
        conn.execute("INSERT OR IGNORE INTO capture_artifact (capture_id, kind, sha256, path) VALUES (?, 'raw_text', ?, ?)",
                     (capture_id, sha, rel(path, root)))
        return capture_id, text

    with conn:
        conn.execute("INSERT OR IGNORE INTO import_run (run_id, kind, input_path, input_sha256, tool_version, started_at) "
                     "VALUES (?, 'legacy_json', ?, ?, ?, ?)",
                     (run_id, rel(json_path, root), input_sha, f"ppdb {VERSION}",
                      datetime.now(timezone.utc).isoformat(timespec="seconds")))
        for idx, record in enumerate(records):
            record_id = f"{input_sha[:12]}:{idx}"
            company = record.get("company_name") or ""
            source_file = record.get("source_file") or ""
            from_org = ensure_org(conn, company, "legacy_parser_v3")
            if not from_org:
                counts["records_skipped_invalid_company"] += 1
                continue
            capture_id, text, note = None, None, None
            if source_file.startswith("ground_truth"):
                kind = "manual_entry"
                m = re.match(r"ground_truth\(resub of (.+)\)", source_file)
                note = f"resub of {m.group(1)}" if m else None
            elif source_file and (policies_dir / source_file).is_file():
                kind = "raw_file"
                capture_id, text = capture_for(from_org, source_file)
            else:
                kind = "missing_file"
            counts[f"records_{kind}"] += 1
            conn.execute("INSERT OR IGNORE INTO legacy_record (record_id, run_id, idx, company_name, source_file, "
                         "source_kind, capture_id, note, raw_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (record_id, run_id, idx, company, source_file or None, kind, capture_id, note, dumps(record)))
            origin = "legacy_manual_entry" if kind == "manual_entry" else "legacy_parser_v3"
            for section, key, mapper in (("data_outsourcing", "trustee", outsourcing_fields),
                                         ("third_party_provision", "recipient", third_party_fields)):
                for item_index, item in enumerate(record.get(section) or []):
                    counts[f"items_{section}"] += 1
                    name = item.get(key) or ""
                    to_org = ensure_org(conn, name, "legacy_parser_v3")
                    if not to_org:
                        counts["items_skipped_invalid_name"] += 1
                        continue
                    if to_org == from_org:
                        counts["items_skipped_self"] += 1
                        continue
                    claim_kind, task, task_status, purpose = mapper(item)
                    claim_id = stable_id("clm", record_id, section, item_index, name)
                    conn.execute(
                        "INSERT OR IGNORE INTO claim (claim_id, run_id, from_org_id, to_org_id, to_name_raw, kind, task, "
                        "task_status, purpose, origin, origin_detail, extractor_version, capture_id, legacy_record_id, "
                        "item_index) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'parse_to_json_v3', ?, ?, ?)",
                        (claim_id, run_id, from_org, to_org, name, claim_kind, task, task_status, purpose, origin,
                         item.get("recovered_by"), capture_id, record_id, item_index))
                    counts[f"claims_{claim_kind}"] += 1
                    if text is not None:
                        status, start, end, quote = locate(text, name_variants(name), claim_kind)
                        conn.execute("INSERT OR IGNORE INTO evidence (evidence_id, claim_id, capture_id, quote, char_start, "
                                     "char_end, locator_status, method) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                                     (stable_id("ev", claim_id, LOCATOR), claim_id, capture_id, quote, start, end,
                                      status, LOCATOR))
                        counts[f"evidence_{status}"] += 1
                    else:
                        conn.execute("INSERT OR IGNORE INTO evidence (evidence_id, claim_id, locator_status, method) "
                                     "VALUES (?, ?, 'no_raw', ?)", (stable_id("ev", claim_id, LOCATOR), claim_id, LOCATOR))
                        counts["evidence_no_raw"] += 1
                    for obs in OBSERVATION_KEYS:
                        if obs in item and item[obs] is not None:
                            value = json.dumps(item[obs]) if isinstance(item[obs], bool) else str(item[obs])
                            conn.execute("INSERT OR IGNORE INTO org_observation (org_id, kind, value, observed_at, source) "
                                         "VALUES (?, ?, ?, 'unknown', 'legacy_parser_v3')", (to_org, obs, value))
        existing = conn.execute("SELECT counts_json FROM import_run WHERE run_id = ?", (run_id,)).fetchone()[0]
        if existing is None:
            conn.execute("UPDATE import_run SET counts_json = ? WHERE run_id = ?", (dumps(dict(counts)), run_id))
    return run_id, dict(counts)

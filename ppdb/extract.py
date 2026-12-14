"""표 기반 관계 추출기(table-v1). 새 캡처의 tables.json에서 위탁·재위탁·제3자 제공 표를 찾아 주장을 만든다.

주장은 번들에서 결정적으로 다시 만들어지는 파생물이라 build 때마다 생성한다. 모든 주장은 candidate다.
"""
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .legacy import _section_score, ensure_org, name_variants
from .names import canonical_name
from .util import ROOT, dumps, stable_id

VERSION = "table-v3"
# 한 셀에 판매 대리점 수천 곳을 나열한 표(옛 SK텔레콤 방침)가 있다. 이름마다 주장을 만들면 DB가 GB 단위로 커진다.
MAX_NAMES_PER_CELL = 200
MAX_CELL_CHARS = 2000
RUN_ID = f"extract:{VERSION}"

SUB_COL = re.compile(r"재\s*위탁(?!\s*(업무|내용|하는))|재\s*수탁")
NAME_COL = re.compile(r"위탁\s*받는\s*자|수탁(?!\s*(업무|내용|목적|사무))|위탁\s*협력\s*회사|위탁\s*업체|업체\s*명|회사\s*명|"
                      r"제공\s*받는\s*자(?!의)|제공\s*대상|제공\s*기관|이전\s*받는\s*자(?!의)")
TASK_COL = re.compile(r"업무|목적|내용")
ITEMS_COL = re.compile(r"항목|종류|제공되는\s*개인정보")
SERVICE_COL = re.compile(r"구분|서비스")
OUTSOURCING_HINT = re.compile(r"위탁|수탁")
PROVISION_HINT = re.compile(r"제공|이전")
AMBIGUOUS_NAME = re.compile(r"제공\s*대상|업체\s*명|회사\s*명|^업체$")
SPLIT = re.compile(r"\s*(?:,|/|、|ㆍ|·|;|\s-\s)\s*")
NOT_NAME = re.compile(r"^(해당\s*없음|없음|-|–|—|미정|기타|등)$|[.。]$|\d{4}\s*[.년]|"
                      r"^\d+\s*(년|개월|달|주|일|시간)|까지$|추적|쿠키|cookie|"
                      r"@|\d{2,4}-\d{3,4}-\d{4}|https?://|"
                      r"(담당|부서|부서명|팀|책임자|담당자|상담원|성명|구분|연락처|전자우편|이메일|응대|청구 접수)$|"
                      r"\s(운영|관리|개발|유지보수|발송|대행|처리|지원|업무|제공|수행|분석|구축)$", re.I)
NAME_TASK_PAIR = re.compile(r"([^:\n]{2,80}?)\s*:\s*")
# 브라우저 설정 안내(예: '설정 > 쿠키')가 업무 칸에 있는 행은 관계가 아니다.
GUIDE_ROW = re.compile(r"\S\s*>\s*\S.*>|설정\s*>|브라우저")
NON_RELATION_TABLE = re.compile(r"쿠키|cookie|보유\s*기간만|파기\s*방법", re.I)


def header_index(rows):
    """앞 3행 중 열 이름 키워드가 가장 많이 맞는 행."""
    best, best_score = None, 0
    for i, row in enumerate(rows[:3]):
        score = sum(bool(NAME_COL.search(c) or SUB_COL.search(c) or TASK_COL.search(c) or ITEMS_COL.search(c))
                    for c in row if len(c) <= 40)
        if score > best_score:
            best, best_score = i, score
    return best if best_score >= 2 else None


def classify_table(header):
    """[(kind, name_col, parent_col, task_col)]. 수탁자 열과 재수탁자 열이 함께 있으면 둘 다 만든다."""
    cols = [(i, c) for i, c in enumerate(header) if len(c) <= 40]
    sub = next((i for i, c in cols if SUB_COL.search(c) and not TASK_COL.search(c)), None)
    names = [i for i, c in cols if NAME_COL.search(c) and not SUB_COL.search(c)]
    tasks = [i for i, c in cols if TASK_COL.search(c) and i not in names and i != sub]
    sub_tasks = [i for i in tasks if SUB_COL.search(header[i]) or re.search(r"재\s*위탁", header[i])]
    own_tasks = [i for i in tasks if i not in sub_tasks]
    specs = []
    joined = " ".join(c for _, c in cols)
    if NON_RELATION_TABLE.search(joined):
        return []  # 쿠키·보유기간 표는 관계 표가 아니다
    if names:
        if OUTSOURCING_HINT.search(joined):
            kind = "outsourcing"
        elif PROVISION_HINT.search(header[names[0]]) or PROVISION_HINT.search(joined):
            kind = "third_party_provision"
        else:
            kind = None
        if kind:
            prefer = "업무" if kind == "outsourcing" else "목적"
            task = next((i for i in own_tasks if prefer in header[i]), own_tasks[0] if own_tasks else None)
            specs.append((kind, names[0], None, task))
    if sub is not None:
        specs.append(("sub_outsourcing", sub, names[0] if names else None, sub_tasks[0] if sub_tasks else None))
    return specs


def pick(header, regex, exclude, prefer=None):
    cands = [i for i, c in enumerate(header) if i not in exclude and len(c) <= 40 and regex.search(c)]
    if prefer:
        preferred = [i for i in cands if prefer.search(header[i])]
        if preferred:
            return preferred[0]
    return cands[0] if cands else None


def split_names(cell: str):
    out = []
    if NAME_TASK_PAIR.search(cell) and not re.search(r"https?:", cell):
        # "회사A: 업무 - 회사B, 회사C: 업무" 형태면 콜론 왼쪽만 이름으로 본다.
        segments = re.split(r"\s+-\s+|^-\s*|\n|•|·", cell)
        cell = ", ".join(seg.split(":", 1)[0] for seg in segments if ":" in seg)
    for part in SPLIT.split(cell):
        part = re.sub(r"\s*등\s*\)?$", "", part.strip(" -•∙*·\t")).strip()
        if part.endswith(")") and part.count("(") < part.count(")"):
            part = part[:-1].strip()  # 짝이 없는 닫는 괄호(목록이 잘린 흔적)
        if 2 <= len(part) <= 60 and not NOT_NAME.search(part):
            out.append(part)
    return out


def locate_row(text: str, name: str, kind: str, hint: str):
    """이름 위치. 같은 줄에 업무·목적 셀 앞부분이 있으면 그 줄을 우선한다."""
    variants = name_variants(name)
    hits = []
    for v in sorted(variants, key=len, reverse=True):
        start = text.find(v)
        while start >= 0:
            if not any(s <= start < e for s, e in hits):
                hits.append((start, start + len(v)))
            start = text.find(v, start + 1)
    if not hits:
        return "not_found", None, None, None
    hits.sort()

    def line_of(pos):
        a = text.rfind("\n", 0, pos) + 1
        b = text.find("\n", pos)
        return text[a: b if b >= 0 else len(text)]

    hint = (hint or "")[:15]
    chosen = (next((h for h in hits if hint and hint in line_of(h[0])), None)
              or next((h for h in hits if _section_score(text, h[0], kind)), None) or hits[0])
    return ("exact" if len(hits) == 1 else "ambiguous"), chosen[0], chosen[1], line_of(chosen[0]).strip()[:300]


def sub_header_spec(sub_header):
    """2단 머리글의 아래 행에서 (재수탁자 열, 재위탁 업무 열)을 찾는다."""
    if not sub_header or any(len(c) > 40 for c in sub_header):
        return None
    sub = next((i for i, c in enumerate(sub_header) if SUB_COL.search(c) and not TASK_COL.search(c)), None)
    task = next((i for i, c in enumerate(sub_header) if re.search(r"재\s*(위탁|수탁)", c) and TASK_COL.search(c)), None)
    return (sub, task) if sub is not None and task is not None else None


def row_claims(specs, sub_spec, row):
    """한 행에서 (kind, 이름 셀, 업무·목적, 상위 수탁자) 목록."""
    cell = lambda i: row[i].strip() if i is not None and i < len(row) else ""
    out = []
    for kind, name_col, parent_col, task_col in specs:
        if sub_spec and kind == "outsourcing":
            sub_col, sub_task = sub_spec
            if cell(sub_col) == cell(sub_task) or not cell(sub_task):
                out.append((kind, cell(name_col), cell(sub_col) or None, None))  # colspan 행: 수탁자 행
            else:
                out.append(("sub_outsourcing", cell(sub_col), cell(sub_task) or None, cell(name_col) or None))
            continue
        out.append((kind, cell(name_col), cell(task_col) or None, cell(parent_col) or None))
    return out


def extract_capture(conn, capture, text: str, tables: list, counts: Counter, version: str = VERSION):
    from_org = capture["org_id"]
    previous = None  # 머리글만 있는 표 다음에 본문 표가 오는 경우를 잇는다
    for t_index, table in enumerate(tables):
        rows = table.get("rows") or []
        if not rows:
            continue
        h = header_index(rows)
        if h is not None:
            header = rows[h]
            specs = classify_table(header)
            sub_spec = sub_header_spec(rows[h + 1]) if h + 1 < len(rows) else None
            start = h + 2 if sub_spec else h + 1
        elif (previous and previous["frame"] == table.get("frame") and previous["index"] == t_index - 1
              and len(previous["header"]) == len(rows[0])):
            header, specs, sub_spec, start = previous["header"], previous["specs"], previous["sub_spec"], 0
            counts["tables_inherited_header"] += 1
        else:
            counts["tables_no_header"] += 1
            previous = None
            continue
        kind_basis = "header"
        if h is not None and specs and specs[0][0] == "third_party_provision" and AMBIGUOUS_NAME.search(header[specs[0][1]]):
            # '제공대상'처럼 모호한 머리글은 표가 놓인 절(위탁/제3자 제공)로 유형을 정한다.
            name_head = header[specs[0][1]]
            nth = 0
            for t in tables[:t_index]:
                rows_t = t.get("rows") or []
                hh = header_index(rows_t)
                nth += hh is not None and name_head in rows_t[hh]
            pos = -1
            for _ in range(nth + 1):  # 같은 머리글 셀이 앞 표에 몇 번 나왔는지로 이 표의 위치를 찾는다
                pos = text.find(name_head, pos + 1)
                if pos < 0:
                    break
            if pos >= 0 and _section_score(text, pos, "outsourcing"):
                specs = [("outsourcing",) + tuple(specs[0][1:])] + specs[1:]
                kind_basis = "section"
                counts["tables_kind_from_section"] += 1
        previous = ({"frame": table.get("frame"), "index": t_index, "header": header, "specs": specs,
                     "sub_spec": sub_spec} if specs else None)
        if not specs:
            counts["tables_unclassified"] += 1
            continue
        for kind, *_ in specs:
            counts[f"tables_{kind}"] += 1
        if sub_spec:
            counts["tables_two_level_header"] += 1
        used = {c for spec in specs for c in spec[1:] if c is not None} | (set(sub_spec) if sub_spec else set())
        items_col = pick(header, ITEMS_COL, used)
        service_col = pick(header, SERVICE_COL, used | {items_col})
        for r_index in range(start, len(rows)):
            row = rows[r_index]
            if row == header:
                continue
            cell = lambda i: row[i].strip() if i is not None and i < len(row) else ""
            if GUIDE_ROW.search(" ".join(row)):
                counts["rows_skipped_guide"] += 1
                continue
            for kind, name_cell, task_value, parent in row_claims(specs, sub_spec, row):
                names = split_names(name_cell)
                if len(names) > MAX_NAMES_PER_CELL:
                    counts["rows_skipped_bulk_list"] += 1
                    continue
                if task_value and task_value == name_cell:
                    task_value = None  # 이름 셀이 업무 열까지 병합된 행
                task_value = task_value[:MAX_CELL_CHARS] if task_value else task_value
                for p_index, name in enumerate(names):
                    to_org = ensure_org(conn, name, version)
                    if not to_org or to_org == from_org:
                        counts["rows_skipped_name"] += 1
                        continue
                    detail = {"table": t_index, "frame": table.get("frame"), "row": r_index, "header": [h[:200] for h in header]}
                    if kind_basis != "header":
                        detail["kind_basis"] = kind_basis
                    if start == 0:
                        detail["header_from_table"] = t_index - 1
                    if cell(service_col):
                        detail["service"] = cell(service_col)[:MAX_CELL_CHARS]
                        if r_index in table.get("carried_rows", ()):
                            detail["service_carried"] = True  # PDF 이어지는 행: 윗행 서비스명을 물려받음
                    if parent:
                        detail["parent"] = parent
                    claim_id = stable_id("clm", capture["capture_id"], version, t_index, kind, r_index, p_index, name)
                    is_tp = kind == "third_party_provision"
                    conn.execute(
                        "INSERT OR IGNORE INTO claim (claim_id, run_id, from_org_id, to_org_id, to_name_raw, kind, task, "
                        "task_status, purpose, data_categories, origin, origin_detail, extractor_version, capture_id, "
                        "item_index) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'extractor', ?, ?, ?, ?)",
                        (claim_id, f"extract:{version}", from_org, to_org, name, kind, None if is_tp else task_value,
                         "present" if task_value else "missing", task_value if is_tp else None,
                         cell(items_col)[:MAX_CELL_CHARS] or None, dumps(detail), version, capture["capture_id"], r_index))
                    status, start_pos, end_pos, quote = locate_row(text, name, kind, task_value)
                    conn.execute("INSERT OR IGNORE INTO evidence (evidence_id, claim_id, capture_id, quote, char_start, "
                                 "char_end, locator_status, method) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                                 (stable_id("ev", claim_id, version), claim_id, capture["capture_id"], quote, start_pos,
                                  end_pos, status, f"{version}-locator"))
                    counts[f"claims_{kind}"] += 1
                    counts[f"evidence_{status}"] += 1


TEXT_VERSION = "text-v2"
INLINE_VERSION = "inline-v1"
# "위탁받는 자 (수탁자) : (주)A", "위탁 대상자 : B", "수탁업체: C", "제공받는 자 : D" 같은 한 줄 기재
INLINE_LABEL = re.compile(r"^[\s\-•·*\d)①-⑳.]*(위탁\s*받는\s*자|수탁\s*(?:자|업체|사|기관)(?:명)?|위탁\s*대상자|재\s*수탁\s*자|"
                          r"재\s*위탁\s*받는\s*자|제공\s*받는\s*자|이전\s*받는\s*자)\s*(?:\([^)]*\))?\s*[:：]\s*(.+)$")
INLINE_TASK = re.compile(r"^[\s\-•·*\d)①-⑳.]*(위탁\s*(?:하는\s*)?업무(?:\s*(?:의\s*)?내용)?|업무\s*내용|제공\s*목적|이용\s*목적)\s*[:：]\s*(.+)$")


def inline_claims(text: str):
    """[(kind, 이름 칸, 업무·목적, 줄 번호)] — 표가 아니라 '라벨: 값' 한 줄로 적은 경우."""
    lines = text.split("\n")
    out = []
    for n, line in enumerate(lines):
        m = INLINE_LABEL.match(line.strip())
        if not m:
            continue
        label, value = m.group(1), m.group(2).strip()
        if re.search(r"재\s*(수탁|위탁)", label):
            kind = "sub_outsourcing"
        elif re.search(r"제공|이전", label):
            kind = "third_party_provision"
        else:
            kind = "outsourcing"
        task = None
        for nxt in lines[n + 1:n + 4]:
            t = INLINE_TASK.match(nxt.strip())
            if t:
                task = t.group(2).strip()
                break
        out.append((kind, value, task, n))
    return out


def extract_inline(conn, capture, text, counts, existing):
    for kind, cell, task, line_no in inline_claims(text):
        names = split_names(cell)
        if len(names) > MAX_NAMES_PER_CELL:
            counts["inline_skipped_bulk_list"] += 1
            continue
        task = task[:MAX_CELL_CHARS] if task else task
        for p_index, name in enumerate(names):
            to_org = ensure_org(conn, name, INLINE_VERSION)
            if not to_org or to_org == capture["org_id"] or (to_org, kind) in existing:
                continue
            existing.add((to_org, kind))
            claim_id = stable_id("clm", capture["capture_id"], INLINE_VERSION, line_no, p_index, name)
            is_tp = kind == "third_party_provision"
            conn.execute(
                "INSERT OR IGNORE INTO claim (claim_id, run_id, from_org_id, to_org_id, to_name_raw, kind, task, task_status, "
                "purpose, origin, origin_detail, extractor_version, capture_id, item_index) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'extractor', ?, ?, ?, ?)",
                (claim_id, f"extract:{INLINE_VERSION}", capture["org_id"], to_org, name, kind, None if is_tp else task,
                 "present" if task else "missing", task if is_tp else None, dumps({"line": line_no + 1}), INLINE_VERSION,
                 capture["capture_id"], line_no))
            status, start, end, quote = locate_row(text, name, kind, task)
            conn.execute("INSERT OR IGNORE INTO evidence (evidence_id, claim_id, capture_id, quote, char_start, char_end, "
                         "locator_status, method) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         (stable_id("ev", claim_id, INLINE_VERSION), claim_id, capture["capture_id"], quote, start, end, status,
                          f"{INLINE_VERSION}-locator"))
            counts[f"inline_claims_{kind}"] += 1


SECTION_START = re.compile(r"(제\s*\d+\s*조|\d+\s*[.)]|[가나다라마바사아자차카타파하]\s*[.)]|[\[<【■□▶●○◆◇]|부\s*칙)")


def text_tables(text: str):
    """본문의 탭 구분 블록을 표처럼 만든다. 머리글 줄 다음에 행이 이어진다(빈 줄 허용).

    text-v2(PDF `pdftotext -layout` 대응, 위탁 표에만 적용):
    - 머리글보다 한 칸 적은 행은 첫 칸(서비스명)이 병합된 이어지는 행으로 보고, 마지막 온전한 행의 첫 칸을 물려받는다.
      예: '행복커뮤니티 / SK브로드밴드 / 서버 운용' 다음 'SK플래닛 / 서버 운용'은 같은 서비스의 다음 수탁자다.
      물려받은 칸은 행의 "carried" 목록에 남긴다.
    - 한 칸짜리 줄(80자 이하)은 줄바꿈으로 잘린 셀로 보고 윗행 마지막 칸에 붙인다. 연속 41줄째이거나 긴 줄·절 제목이면
      표가 끝난 것으로 본다. 표 안의 ※ 주석 줄은 건너뛴다.
    - 관계 표 머리글처럼 보이는 행이 나오면 새 표로 넘긴다. 머리글보다 칸이 많은 깨진 줄은 연속 3줄까지 건너뛴다.
    제3자 제공 표는 열이 많고 줄바꿈이 심해 이어 붙이면 항목명이 이름으로 잡히므로, 예전 규칙(text-v1)을 쓴다.
    """
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        cells = lines[i].split("\t")
        kinds = classify_table(cells) if len(cells) >= 2 and header_index([cells]) == 0 else []
        if kinds:
            lenient = all(k[0] in ("outsourcing", "sub_outsourcing") for k in kinds)
            rows, carried, j, singles, last_full, skipped = [cells], [], i + 1, 0, None, 0
            while j < len(lines):
                if not lines[j].strip():
                    j += 1
                    continue
                row = lines[j].split("\t")
                if lenient and len(row) == 1 and len(rows) > 1:
                    piece = row[0].strip()
                    if piece.startswith("※"):
                        j += 1  # 표 안의 주석 줄
                        continue
                    if singles >= 40 or len(piece) > 80 or SECTION_START.match(piece):
                        break
                    rows[-1][-1] = (rows[-1][-1] + " " + piece).strip()
                    singles += 1
                    j += 1
                    continue
                singles = 0
                if lenient and len(row) > len(cells) + 1 and skipped < 3:
                    skipped += 1  # 단어마다 칸이 갈라진 깨진 줄은 건너뛴다
                    j += 1
                    continue
                if len(row) < 2 or len(row) > len(cells) + 1 or (lenient and header_index([row]) == 0 and classify_table(row)):
                    break
                skipped = 0
                if lenient and len(row) == len(cells) - 1 and last_full is not None:
                    row = [last_full[0]] + row
                    carried.append(len(rows))
                elif len(row) == len(cells):
                    last_full = row
                rows.append(row + [""] * (len(cells) - len(row)))
                j += 1
            if len(rows) > 1:
                out.append({"frame": 0, "index": len(out), "header_row": 0, "rows": rows, "text_line": i + 1,
                            "carried_rows": carried})
            i = j
        else:
            i += 1
    return out


def run(conn, root: Path = ROOT):
    counts = Counter()
    with conn:
        for version in (VERSION, TEXT_VERSION, INLINE_VERSION):
            conn.execute("INSERT OR IGNORE INTO import_run (run_id, kind, input_path, input_sha256, tool_version, started_at) "
                         "VALUES (?, 'extract', 'data/captures', NULL, ?, ?)",
                         (f"extract:{version}", version, datetime.now(timezone.utc).isoformat(timespec="seconds")))
        for cap in conn.execute("SELECT c.capture_id, c.org_id, c.bundle_path, d.raw_path FROM capture c "
                                "JOIN document d ON d.sha256 = c.sha256 WHERE c.method != 'legacy' AND c.status = 'ok' "
                                "ORDER BY c.capture_id").fetchall():
            tables_path = root / cap["bundle_path"] / "tables.json"
            if not tables_path.exists():
                meta_path = root / cap["bundle_path"] / "meta.json"
                if meta_path.exists():
                    from .collect import bundle_file
                    tables_path = bundle_file((root / cap["bundle_path"]).parent,
                                              json.loads(meta_path.read_text(encoding="utf-8")), "tables.json")
            if not tables_path.exists():
                continue
            text = (root / cap["raw_path"]).read_text(encoding="utf-8")
            before = counts["claims_total"] = sum(v for k, v in counts.items() if k.startswith("claims_") and k != "claims_total")
            extract_capture(conn, cap, text, json.loads(tables_path.read_text(encoding="utf-8")), counts)
            after = sum(v for k, v in counts.items() if k.startswith("claims_") and k != "claims_total")
            if after == before:  # <table>이 없거나 관계 표를 못 찾으면 탭 구분 본문을 표로 본다
                fallback = Counter()
                extract_capture(conn, cap, text, text_tables(text), fallback, TEXT_VERSION)
                for k, v in fallback.items():
                    counts[f"text_{k}"] += v
            existing = {(r[0], r[1]) for r in conn.execute("SELECT to_org_id, kind FROM claim WHERE capture_id = ?",
                                                            (cap["capture_id"],))}
            extract_inline(conn, cap, text, counts, existing)
            counts["captures"] += 1
        counts.pop("claims_total", None)
        conn.execute("UPDATE import_run SET counts_json = ? WHERE run_id = ?", (dumps(dict(counts)), RUN_ID))
    return dict(counts)

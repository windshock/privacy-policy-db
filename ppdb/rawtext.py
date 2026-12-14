"""레거시 원문 텍스트의 헤더 해석과 문서 품질 휴리스틱."""
import re

QUALITY_VERSION = "heuristic-v2"

# 개인정보처리방침의 필수 기재 항목에 대응하는 표현.
POLICY_TERMS = {
    "title": r"개인정보\s*처리\s*방침|개인정보\s*취급\s*방침",
    "purpose": r"처리\s*(하는\s*)?목적|수집\s*(및\s*)?이용\s*목적",
    "retention": r"보유\s*(및\s*)?이용\s*기간|보유\s*기간",
    "destruction": r"파기",
    "outsourcing": r"위탁",
    "third_party": r"제\s*3\s*자",
    "subject_rights": r"정보\s*주체",
    "officer": r"보호\s*책임자",
}
ERROR_PATTERNS = (r"403\s*Forbidden|404\s*Not\s*Found|Access\s*Denied|Request\s*blocked|"
                  r"페이지를\s*찾을\s*수\s*없|요청하신\s*페이지|접근이\s*(차단|거부)|"
                  r"Just\s*a\s*moment|Error\s*50\d|서비스\s*점검")
# 수탁사 목록 발췌: "- 회사: 업무" 또는 탭 구분 행. 전체 방침은 아니지만 관계 근거로 쓸 수 있다.
LIST_LINE = re.compile(r"^\s*(?:[-•·*]\s*\S.{0,60}:\s*\S|\S[^\t\n]{0,60}\t\S)", re.M)
REDIRECT_HOSTS = ("vertexaisearch.cloud.google.com",)


def parse_header(text: str) -> dict:
    """첫 10줄에서 COMPANY/DOMAIN/SOURCE URL 또는 Title/Source 형식 헤더를 읽는다."""
    header = {}
    for line in text.splitlines()[:10]:
        for key, label in (("company", "COMPANY:"), ("domain", "DOMAIN:"),
                           ("source_url", "SOURCE URL:"), ("source", "Source:")):
            if line.startswith(label) and key not in header:
                header[key] = line[len(label):].strip()
    return header


def source_url(header: dict):
    """(url, url_basis). 검색 그라운딩 리디렉트 주소는 원 출처가 아니므로 URL로 쓰지 않는다."""
    url = header.get("source_url") or header.get("source")
    if not url:
        return None, "unknown"
    if any(host in url for host in REDIRECT_HOSTS):
        return None, "header_redirect"
    return url, "header"


def classify(text: str):
    """(doc_quality, quality_basis). wrong_company와 policy_with_noise는 수동 판정으로만 붙인다."""
    hits = sorted(name for name, pattern in POLICY_TERMS.items() if re.search(pattern, text))
    error = re.search(ERROR_PATTERNS, text) if len(text) < 3000 else None
    if error and len(hits) < 3:
        quality = "error_page"
    elif len(hits) >= 5:
        quality = "policy"
    elif len(hits) >= 3:
        quality = "unknown"
    else:
        quality = "not_policy"
    list_lines = len(LIST_LINE.findall(text))
    excerpt = quality == "not_policy" and "outsourcing" in hits and list_lines >= 5
    if excerpt:
        quality = "unknown"
    basis = f"{QUALITY_VERSION}: terms={','.join(hits) or '-'}"
    if excerpt:
        basis += f"; trustee_list_excerpt lines={list_lines}"
    if error:
        basis += f"; error={error.group(0)!r}"
    return quality, basis


def load_overrides(path):
    """수동 품질 판정. 원문 SHA-256이 같을 때만 적용한다(내용이 바뀌면 다시 판정)."""
    import json
    from pathlib import Path
    path = Path(path) if path else None
    if not path or not path.exists():
        return {}
    rows = (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return {row["sha256"]: row for row in rows}


def judge(text: str, sha256: str, overrides: dict):
    """(doc_quality, quality_basis). 수동 판정이 있으면 휴리스틱보다 우선한다."""
    quality, basis = classify(text)
    manual = overrides.get(sha256)
    if manual:
        return manual["doc_quality"], (f"manual({manual['reviewer']} {manual['reviewed_at']}): {manual['note']}"
                                       f"; was {basis}")
    return quality, basis


EFFECTIVE_HINT = re.compile(r"(시행\s*일자?|시행일|적용\s*일자?|공고\s*일자?)[^\n]{0,40}?"
                            r"(\d{4})\s*[.\-년/]\s*(\d{1,2})\s*[.\-월/]\s*(\d{1,2})")


def effective_candidates(text: str):
    """시행일 후보 (YYYY-MM-DD, 문자 위치) 목록. 확정값이 아니다."""
    out = []
    for m in EFFECTIVE_HINT.finditer(text):
        y, mo, d = int(m.group(2)), int(m.group(3)), int(m.group(4))
        if 1990 <= y <= 2100 and 1 <= mo <= 12 and 1 <= d <= 31:
            out.append((f"{y:04d}-{mo:02d}-{d:02d}", m.start()))
    return out


def effective_date(text: str, not_after: str = None):
    """(YYYY-MM-DD, 근거 문구) 또는 (None, None). '시행' 표현을 '공고·적용'보다 우선한다.
    같은 종류의 날짜가 여러 개면 not_after(수집일) 이전 중 가장 늦은 날짜를 쓴다. 확정값이 아니라 후보다."""
    found = []
    for m in EFFECTIVE_HINT.finditer(text):
        y, mo, d = int(m.group(2)), int(m.group(3)), int(m.group(4))
        if 1990 <= y <= 2100 and 1 <= mo <= 12 and 1 <= d <= 31:
            date = f"{y:04d}-{mo:02d}-{d:02d}"
            if not_after and date > not_after[:10]:
                continue
            found.append((0 if "시행" in m.group(1) else 1, date, m.group(0).strip()))
    if not found:
        return None, None
    best_rank = min(f[0] for f in found)
    date, snippet = max((f[1], f[2]) for f in found if f[0] == best_rank)
    distinct = len({f[1] for f in found if f[0] == best_rank})
    return date, f"text: '{snippet[:80]}'" + (f" (같은 종류 날짜 {distinct}개 중 최신)" if distinct > 1 else "")

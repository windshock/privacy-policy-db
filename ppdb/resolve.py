"""검색 엔진으로 조직의 공식 도메인 후보를 찾는다(URL 탐색 5단계, 다른 경로로 도메인을 모를 때만).

검색 결과는 재현성이 낮으므로 검색어·상위 결과·고른 도메인을 모두 data/discovery/domain_search.jsonl에 남긴다.
고른 도메인은 확인된 사실이 아니라 후보다(confidence=search_top). 이후 discover가 실제 방침 링크를 찾아야 쓰인다.
"""
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from .names import canonical_name

SKIP_HOSTS = re.compile(r"(namu\.wiki|wikipedia\.org|saramin|jobkorea|jobplanet|incruit|catch\.co\.kr|blog\.|tistory|"
                        r"youtube|facebook|instagram|linkedin|twitter|x\.com|thevc|crunchbase|play\.google|apps\.apple|"
                        r"onestore|news|daum\.net|naver\.com|nate\.com|zum\.com|dart\.fss|kisline|nicebizinfo|wanted\.co\.kr|"
                        r"rocketpunch|innoforest|bloter|zdnet|etnews|hankyung|mk\.co\.kr|chosun|joongang|donga|yna\.co\.kr|"
                        r"kakao\.com/channel|pf\.kakao|map\.)", re.I)
GOVERNMENT = re.compile(r"(청|부|처|공단|공사|법원|위원회|기금|원|센터|재단|협회|본부|검찰|경찰|시청|구청|군청)$")


SENTENCE_HINT = re.compile(r"[*:※]|제공받는\s*자|위하여|경우|합니다|입니다|하는\s|으로\s|에게\s")


def plausible_org_name(name: str) -> bool:
    """추출 잡음(문장 조각)이 기관명으로 들어온 경우를 거른다."""
    clean = re.sub(r"\([^)]*\)", "", name or "").strip()
    return 2 <= len(clean) <= 30 and not SENTENCE_HINT.search(clean)


def candidate_names(names):
    """괄호 속 잡음을 빼고, 공공기관형 이름과 중복을 거른다."""
    out, seen = [], set()
    for raw in names:
        name = re.sub(r"\([^)]*\)", "", raw).strip(" ,")
        canon = canonical_name(name)
        if not canon or canon in seen or not plausible_org_name(name) or GOVERNMENT.search(canon):
            continue
        seen.add(canon)
        out.append((raw, name))
    return out


def pick_domain(results):
    for rank, r in enumerate(results, 1):
        host = (urlsplit(r.get("href") or "").hostname or "").lower()
        if host and not SKIP_HOSTS.search(host):
            return host.removeprefix("www."), rank
    return None, None


def run(names, out_path: Path, pause=2.0, max_results=5):
    from duckduckgo_search import DDGS
    rows = []
    with DDGS() as ddgs:
        for raw, name in candidate_names(names):
            query = f"{name} 공식 홈페이지"
            try:
                results = list(ddgs.text(query, region="kr-kr", max_results=max_results))
                error = None
            except Exception as exc:  # 검색 제한 등은 기록하고 넘어간다
                results, error = [], f"{type(exc).__name__}: {str(exc)[:120]}"
            domain, rank = pick_domain(results)
            row = {"org_id": f"org:{canonical_name(name)}", "org_name": name, "raw_name": raw, "query": query,
                   "engine": "duckduckgo_search", "results": [{"title": r.get("title"), "href": r.get("href")} for r in results],
                   "domain": domain, "rank": rank, "confidence": "search_top" if domain else None, "error": error,
                   "searched_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            rows.append(row)
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            time.sleep(pause)
    return rows


def as_seeds(rows, seed_for, added_at):
    return [{"org_name": r["org_name"], "domain": r["domain"], "seed_for": seed_for, "seed_reason": "web_search_domain",
             "source_ref": f"duckduckgo_search '{r['query']}' 결과 {r['rank']}위 (data/discovery/domain_search.jsonl)",
             "added_at": added_at} for r in rows if r.get("domain")]

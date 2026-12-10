"""scripts/lib/companyName.js의 canonicalName을 그대로 옮긴 회사명 정규화.

별칭·무효 토큰은 scripts/lib/company_aliases.json을 JS와 함께 쓴다.
tests/test_names.py가 데이터셋의 모든 이름에서 JS 결과와 같은지 확인한다.
"""
import json
import re

from .util import ROOT

_DICT = json.loads((ROOT / "scripts/lib/company_aliases.json").read_text(encoding="utf-8"))
ALIASES = _DICT["aliases"]
DENYLIST = set(_DICT["denylist"])

# JS 정규식의 \s와 같은 문자 집합(ECMAScript WhiteSpace + LineTerminator).
_JS_SPACE = "[\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+"
# JS 정규식의 .(줄 종결 문자를 제외한 모든 문자).
_JS_DOT = "[^\n\r\u2028\u2029]"


def canonical_name(value) -> str:
    name = str(value or "")
    name = re.sub(r"\.txt\Z", "", name)
    name = re.sub(f"_{_JS_DOT}+\\Z", "", name)
    name = re.sub(r"\([주합유]\)", "", name)
    name = re.sub(r"[㈜㈔]", "", name)
    name = name.replace("주식회사", "").replace("유한회사", "")
    name = re.sub(_JS_SPACE, "", name)
    if not name or name in DENYLIST:
        return ""
    return ALIASES.get(name, name)

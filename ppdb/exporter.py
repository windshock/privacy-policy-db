"""DB → 레거시 그래프 생성기 입력(parsed_all_policies_v3.json과 같은 형식) 내보내기.

조직마다 새 수집 캡처가 있으면 출처별 최신 캡처의 추출 주장을, 없으면 품질 미달이 아닌 레거시 주장을 쓴다.
재위탁 주장은 "상위 수탁자 → 재수탁자" 레코드로 따로 내보내 위탁 사슬의 깊이를 그래프에 반영한다.
"""
import json
from datetime import datetime, timezone

from . import VERSION
from .query import LOW_QUALITY, latest_captures


def export_legacy(conn, as_of: str):
    latest = latest_captures(conn, as_of)
    new_orgs = {r["org_id"] for r in conn.execute("SELECT DISTINCT org_id FROM capture WHERE method != 'legacy' AND status = 'ok'")}
    records, chains, counts = {}, {}, {"new_capture_claims": 0, "legacy_claims": 0, "sub_chain_edges": 0}
    rows = conn.execute(
        "SELECT d.claim_id, d.from_org_id, d.from_name, d.to_name_raw, d.kind, d.task, d.purpose, d.origin, d.origin_detail, "
        "d.capture_id, d.raw_path, d.doc_quality, c.method FROM claim_detail d LEFT JOIN capture c ON c.capture_id = d.capture_id "
        "WHERE d.origin IN ('extractor', 'legacy_parser_v3') AND d.status != 'rejected'").fetchall()
    for r in rows:
        if r["doc_quality"] in LOW_QUALITY:
            continue
        if r["from_org_id"] in new_orgs:
            if r["origin"] != "extractor" or r["capture_id"] not in latest:
                continue
            counts["new_capture_claims"] += 1
        else:
            if r["origin"] != "legacy_parser_v3":
                continue
            counts["legacy_claims"] += 1
        key = (r["from_name"], r["raw_path"] or r["capture_id"] or "manual")
        rec = records.setdefault(key, {"company_name": r["from_name"], "source_file": key[1],
                                        "data_outsourcing": [], "third_party_provision": []})
        detail = json.loads(r["origin_detail"]) if r["origin_detail"] and r["origin_detail"].startswith("{") else {}
        if r["kind"] == "third_party_provision":
            rec["third_party_provision"].append({"recipient": r["to_name_raw"], "purpose": r["purpose"] or "", "claim_id": r["claim_id"]})
        elif r["kind"] == "sub_outsourcing" and detail.get("parent"):
            chain = chains.setdefault((detail["parent"], r["from_name"]), {
                "company_name": detail["parent"], "source_file": f"sub_outsourcing listed by {r['from_name']}",
                "data_outsourcing": [], "third_party_provision": []})
            chain["data_outsourcing"].append({"trustee": r["to_name_raw"], "task": r["task"] or "", "claim_id": r["claim_id"]})
            counts["sub_chain_edges"] += 1
        else:
            rec["data_outsourcing"].append({"trustee": r["to_name_raw"], "task": r["task"] or "", "claim_id": r["claim_id"]})
    out = sorted(records.values(), key=lambda x: (x["company_name"], x["source_file"]))
    out += sorted(chains.values(), key=lambda x: (x["company_name"], x["source_file"]))
    meta = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tool": f"ppdb {VERSION} export-legacy",
            "as_of": as_of, "records": len(out), **counts,
            "rule": "조직별: 새 수집 캡처가 있으면 출처별 최신 캡처(as_of 기준)의 추출 주장, 없으면 레거시 주장. "
                    "품질 미달 원문과 rejected 주장 제외. 재위탁은 상위 수탁자 → 재수탁자 레코드로 분리."}
    return out, meta

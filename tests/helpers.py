"""합성 픽스처. 실데이터를 쓰지 않는다."""
import json
import tempfile
from pathlib import Path

from ppdb import db

POLICY_A = """COMPANY: 가상상사(주)
DOMAIN: example-a.test
SOURCE URL: https://example-a.test/privacy

개인정보 처리방침
1. 개인정보의 처리 목적
2. 개인정보의 보유 및 이용 기간
3. 개인정보의 파기
4. 개인정보 처리의 위탁
수탁업체: 가상물류 주식회사 / 업무: 배송
수탁업체: 가상콜센터 / 업무: 상담
가상콜센터 재위탁: 가상재위탁
5. 개인정보의 제3자 제공
제공받는 자: 가상카드
6. 정보주체의 권리
7. 개인정보 보호책임자
"""

POLICY_NOISE = """Title: Live Content

Source: https://vertexaisearch.cloud.google.com/grounding-api-redirect/xyz

로그인
장바구니
개인정보처리방침
"""

RECORDS = [
    {"company_name": "가상상사(주)", "source_file": "가상상사(주).txt",
     "data_outsourcing": [
         {"trustee": "가상물류 주식회사", "task": "위탁 업무 (자동추출)", "domain": "logi.test",
          "dns_status": "alive", "zombie": False, "recovered_by": "deep-extract"},
         {"trustee": "가상콜센터", "task": "상담"},
         {"trustee": "가상재위탁", "task": "재위탁"},
         {"trustee": "가상없음", "purpose": "시스템 운영"},
         {"trustee": "가상상사", "task": "위탁 업무 (자동추출)"},
         {"trustee": "수탁사", "task": "위탁 업무 (자동추출)"},
     ],
     "third_party_provision": [{"recipient": "가상카드", "purpose": "제3자 제공 (자동추출)"}]},
    {"company_name": "가상쇼핑", "source_file": "가상쇼핑.txt",
     "data_outsourcing": [{"trustee": "가상콜센터", "task": "위탁 업무 (자동추출)"}], "third_party_provision": []},
    {"company_name": "가상은행", "source_file": "ground_truth(resub of 가상상사)",
     "data_outsourcing": [{"trustee": "가상콜센터", "task": "전화 상담"}], "third_party_provision": []},
]


class Fixture:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.policies = self.root / "data/domain-resolution/policies"
        self.policies.mkdir(parents=True)
        (self.policies / "가상상사(주).txt").write_text(POLICY_A, encoding="utf-8")
        (self.policies / "가상쇼핑.txt").write_text(POLICY_NOISE, encoding="utf-8")
        self.json = self.root / "parsed.json"
        self.json.write_text(json.dumps(RECORDS, ensure_ascii=False), encoding="utf-8")
        self.reviews = self.root / "reviews.jsonl"

    def connect(self, name="test.sqlite"):
        conn = db.connect(self.root / name)
        db.migrate(conn)
        return conn

    def close(self):
        self.tmp.cleanup()

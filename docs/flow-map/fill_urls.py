import json

output_path = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_tier_n_1.json'
with open(output_path, 'r') as f:
    data = json.load(f)

found = {
"AWS": ["https://aws.amazon.com/privacy/"],
"KCB": ["https://www.koreacb.com/", "https://www.allcredit.co.kr/"],
"롯데택배": ["https://www.lotteglogis.com/"],
"슈어엠": ["https://www.surem.com/"],
"(주)마이다스인": ["https://www.jobflex.com/"],
"KSNET": ["https://www.ksnet.co.kr/"],
"현대카드": ["https://www.hyundaicard.com/"],
"(주)센텀인터넷": ["http://ctit.co.kr/"],
"(주)SK매직": ["https://www.skmagic.com/"],
"(주)두인디지텍": [],
"(주)쿠프마케팅": ["https://www.coopmarketing.co.kr/"],
"(주)테라웍스": ["http://www.terraworks.co.kr/"],
"CJ올리브네트웍스": ["https://www.cjolivenetworks.co.kr/"],
"(주)모터엠에이엔": [],
"(주)청호나이스": ["https://www.chunghonais.co.kr/"],
"(주)가온인터내셔날": [],
"(주)나랑살래": [],
"(주)남영이엘티": [],
"(주)넥스코": ["https://www.nexkor.co.kr/"],
"(주)다원씨앤씨": [],
"(주)다일스페이스": ["https://www.dail.org/"],
"(주)대진테크": ["http://www.daejintech.co.kr/"],
"(주)더가온": [],
"(주)드림팩트": [],
"(주)디아씨앤씨": []
}

for d in data:
    if d['company'] in found:
        d['policy_urls'] = found[d['company']]

with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

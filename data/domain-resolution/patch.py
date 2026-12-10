import json

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_multi_3.json', 'r') as f:
    data = json.load(f)

updates = {
    "(주)코스콤": ["https://www.koscom.co.kr/", "https://koscomedu.com/", "https://koscom.cloud/"],
    "(주)코텍": ["http://www.kotec.kr/"],
    "(주)태영건설": ["https://www.taeyoung.com/"],
    "(주)태웅": ["http://www.taewoong.com/"],
    "(주)태웅로직스": ["http://www.taewoonglogis.com/"],
    "(주)티씨케이": ["https://www.tck.co.kr/"],
    "(주)티웨이항공": ["https://www.twayair.com/"],
    "(주)풍산": ["https://www.poongsan.co.kr/"],
    "(주)피엔티": ["http://www.pntbiz.com/"],
    "(주)한국디지털거래소": ["https://flybit.com/"],
    "(주)한국특강": ["http://www.ekosco.com/"],
    "(주)한익스프레스": ["https://www.hanexpress.co.kr/"],
    "(주)현대그린푸드": ["https://www.hyundaigreenfood.com/"],
    "(주)호텔신라": ["https://www.shilla.net/", "https://www.shillaaudit.com/"],
    "(주)화승알앤에이": ["https://www.hwaseung.net/", "http://www.hsrna.com/"]
}

for item in data:
    company = item['company']
    if company in updates:
        item['policy_urls'] = updates[company]
    elif 'policy_urls' not in item:
        item['policy_urls'] = []

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_multi_3.json', 'w') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

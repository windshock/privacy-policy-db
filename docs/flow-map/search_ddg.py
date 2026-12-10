import json
import time
from duckduckgo_search import DDGS

with open('/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_final_1.json', 'r') as f:
    data = json.load(f)

results = []
ddgs = DDGS()

for item in data:
    company = item['company']
    query = f"{company} 개인정보처리방침"
    urls = []
    print(f"Searching for {company}...")
    try:
        search_results = ddgs.text(query, max_results=1)
        for r in search_results:
            urls.append(r['href'])
    except Exception as e:
        print(f"Error searching for {company}: {e}")
    results.append({"company": company, "policy_urls": urls})
    time.sleep(1)

with open('/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_final_1.json', 'w') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done")

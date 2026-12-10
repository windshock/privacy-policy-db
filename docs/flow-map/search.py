import json
import time
from googlesearch import search

with open('/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_final_1.json', 'r') as f:
    data = json.load(f)

results = []
for item in data:
    company = item['company']
    query = f"{company} 개인정보처리방침"
    urls = []
    print(f"Searching for {company}...")
    try:
        for url in search(query, num_results=1, sleep_interval=2):
            urls.append(url)
    except Exception as e:
        print(f"Error searching for {company}: {e}")
    results.append({"company": company, "policy_urls": urls})

with open('/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_final_1.json', 'w') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done")

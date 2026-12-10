import json
import time
from googlesearch import search

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_3.json', 'r') as f:
    data = json.load(f)

results = []
for item in data:
    company = item['company']
    domain = item['domain']
    query = f'"{company}" 개인정보처리방침'
    urls = []
    try:
        for j in search(query, num=3, stop=3, pause=2):
            if 'http' in j:
                urls.append(j)
    except Exception as e:
        print(f"Error for {company}: {e}")
        
    valid_urls = [u for u in urls if domain in u or "privacy" in u.lower() or "policy" in u.lower()]
    if not valid_urls:
        valid_urls = urls[:2]
    clean_urls = list(set(valid_urls))
    results.append({
        "company": company,
        "policy_urls": clean_urls
    })
    print(f"Processed {company}: {clean_urls}")

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_multi_3.json', 'w') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

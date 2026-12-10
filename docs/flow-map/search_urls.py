import json
import time
from googlesearch import search

input_path = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_tier_n_batch_1.json'
output_path = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_tier_n_1.json'

with open(input_path, 'r', encoding='utf-8') as f:
    companies = json.load(f)

results = []
for c in companies:
    name = c['company']
    query = f"{name} 개인정보처리방침" if any('\uac00' <= char <= '\ud7a3' for char in name) else f"{name} privacy policy"
    urls = []
    print(f"Searching for {name}...")
    try:
        for url in search(query, num_results=2):
            urls.append(url)
        time.sleep(1)
    except Exception as e:
        print(f"Error for {name}: {e}")
    
    results.append({
        "company": name,
        "policy_urls": urls
    })

with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done.")

import json
import time
from duckduckgo_search import DDGS

input_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_tier_n_batch_3.json'
output_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_tier_n_3.json'

with open(input_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

# Load existing progress if any
try:
    with open(output_file, 'r', encoding='utf-8') as f:
        existing_results = json.load(f)
    results = [r for r in existing_results if r.get('policy_urls')]
    processed = {r['company'] for r in results}
except FileNotFoundError:
    results = []
    processed = set()

ddgs = DDGS()

for i, item in enumerate(data):
    company = item['company']
    if company in processed:
        continue
        
    query = f"{company} 개인정보처리방침"
    print(f"[{i+1}/{len(data)}] Searching: {query}")
    urls = []
    try:
        results_ddg = list(ddgs.text(query, max_results=3))
        urls = [r['href'] for r in results_ddg]
    except Exception as e:
        print(f"Error for {company}: {e}")
        time.sleep(5)
    
    results.append({"company": company, "policy_urls": urls})
    
    # Save intermediate
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
        
    time.sleep(2) # Avoid rate limiting

print("Done")

import json
import time
from duckduckgo_search import DDGS

input_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_final_3.json'
output_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_final_3.json'

with open(input_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

results = []
with DDGS() as ddgs:
    for item in data:
        company = item['company']
        query = f"{company} 개인정보처리방침 OR 개인정보취급방침"
        policy_urls = []
        
        try:
            # text search
            search_results = list(ddgs.text(query, max_results=3))
            policy_urls = [r['href'] for r in search_results if 'href' in r]
            print(f"Found for {company}: {policy_urls}")
        except Exception as e:
            print(f"Error for {company}: {e}")
            time.sleep(2)
        
        results.append({
            "company": company,
            "policy_urls": policy_urls
        })
        
        time.sleep(1)

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Finished searching and saved to", output_file)

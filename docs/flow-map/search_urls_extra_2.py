import json
import time
from googlesearch import search

input_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_extra_2.json'
output_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_extra_2.json'

with open(input_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

results = []

for idx, item in enumerate(data):
    company_name = item['name']
    query = f"{company_name} 개인정보처리방침"
    urls = []
    print(f"Searching for: {query}")
    try:
        search_results = list(search(query, num=3, stop=3, pause=2.0))
        urls = search_results
    except Exception as e:
        print(f"Error for {company_name}: {e}")
        try:
            time.sleep(2)
            search_results = list(search(query, num=3, stop=3, pause=2.0))
            urls = search_results
        except Exception as e2:
            print(f"Retry failed for {company_name}: {e2}")
    
    results.append({
        "company": company_name,
        "policy_urls": urls
    })

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"Done. Saved to {output_file}")

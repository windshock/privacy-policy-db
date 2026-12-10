import json
import time
from googlesearch import search

input_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_final_3.json'
output_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_final_3.json'

with open(input_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

results = []
for item in data:
    company = item['company']
    query = f"{company} 개인정보처리방침"
    policy_urls = []
    
    try:
        # Search the web and get the top 3 results
        for j in search(query, num_results=3, sleep_interval=2):
            policy_urls.append(j)
        print(f"Found for {company}: {policy_urls}")
    except Exception as e:
        print(f"Error for {company}: {e}")
        time.sleep(5)
    
    results.append({
        "company": company,
        "policy_urls": policy_urls
    })
    
    # Avoid hitting rate limits too hard
    time.sleep(2)

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Finished searching and saved to", output_file)

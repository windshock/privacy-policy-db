import json
import time
from googlesearch import search

with open('/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_final_5.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

results = []
for item in data:
    company = item['company']
    query = f"{company} 개인정보처리방침"
    
    urls = []
    try:
        # Get top 3 results
        count = 0
        for j in search(query, advanced=True, sleep_interval=2):
            urls.append(j.url)
            count += 1
            if count >= 3:
                break
    except TypeError:
        try:
            count = 0
            for j in search(query, num_results=3, sleep_interval=2):
                urls.append(j)
                count += 1
                if count >= 3:
                    break
        except Exception as e:
            print(f"Error searching for {company}: {e}")
    except Exception as e:
        print(f"Error searching for {company}: {e}")
        
    results.append({
        "company": company,
        "policy_urls": urls
    })
    print(f"Processed: {company}")

with open('/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_final_5.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done")

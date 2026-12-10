import json
import subprocess

input_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_extra_2.json'
output_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_extra_2.json'

with open(input_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

results = []

for idx, item in enumerate(data):
    company_name = item['name']
    query = f"{company_name} 개인정보처리방침"
    urls = []
    
    print(f"Searching: {query}")
    try:
        res = subprocess.run(["ddgs", "text", "-k", query, "-m", "1"], capture_output=True, text=True, timeout=5)
        out = res.stdout
        for line in out.splitlines():
            if line.startswith("href"):
                url = line.replace("href", "").strip()
                if url:
                    urls.append(url)
    except Exception as e:
        print(f"Error for {company_name}: {e}")
        
    results.append({
        "company": company_name,
        "policy_urls": urls
    })

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done!")

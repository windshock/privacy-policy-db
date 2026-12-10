import json
import re

log_path = "/Users/1004276/.gemini/antigravity-cli/brain/20515368-dcf6-437e-a95f-9539928b2883/.system_generated/logs/transcript.jsonl"
input_json = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_10.json"
output_json = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_multi_10.json"

with open(input_json, 'r') as f:
    companies = json.load(f)

# Map company name to policy URLs
results = {c["company"]: [] for c in companies}

with open(log_path, 'r') as f:
    lines = f.readlines()

for line in lines:
    try:
        data = json.loads(line)
        if data.get('type') == 'SEARCH_WEB':
            content = data.get('content', '')
            # Extract query: The search for ""한국오라클" 개인정보처리방침"
            query_match = re.search(r'The search for "(.*?)"', content)
            if query_match:
                query = query_match.group(1)
                # company name could be in quotes if query was ""한국오라클" 개인정보처리방침"
                # so query is `"한국오라클" 개인정보처리방침`
                c_match = re.search(r'"(.*?)"', query)
                if c_match:
                    company_name = c_match.group(1)
                else:
                    company_name = query.split()[0]
                
                urls = re.findall(r'\[.*?\]\((https?://.*?)\)', content)
                direct_urls = re.findall(r'https?://[a-zA-Z0-9./\-_]+', content)
                
                final_urls = set()
                for url in urls + direct_urls:
                    if "vertexaisearch" in url:
                        continue
                    if url.endswith(')'):
                        url = url[:-1]
                    final_urls.add(url)
                
                # Try to find a match in results
                # company_name might be a substring or missing (주)
                matched_key = None
                for c in results.keys():
                    if company_name in c or c in company_name:
                        matched_key = c
                        break
                
                if matched_key:
                    results[matched_key].extend(list(final_urls))
    except Exception as e:
        continue

output_data = []
for c in companies:
    urls = list(set(results[c["company"]]))
    output_data.append({
        "company": c["company"],
        "policy_urls": urls
    })

with open(output_json, 'w', encoding='utf-8') as f:
    json.dump(output_data, f, ensure_ascii=False, indent=2)

print("Done parsing")

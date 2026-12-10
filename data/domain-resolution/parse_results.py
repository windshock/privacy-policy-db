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

# find search_web calls and responses
current_query = None
for line in lines:
    try:
        data = json.loads(line)
        
        if 'tool_calls' in data:
            for tc in data['tool_calls']:
                if tc.get('function_name') == 'default_api:search_web':
                    args = tc.get('args', {})
                    if 'query' in args:
                        current_query = args['query']
        
        if data.get('type') == 'TOOL_RESPONSE' and current_query:
            if 'content' in data:
                text = data['content']
                # find URLs
                # the grounding API redirects are often not the direct URLs, but let's just grab any http/https link
                # or [text](link)
                urls = re.findall(r'\[.*?\]\((https?://.*?)\)', text)
                
                # Try to map query back to company
                company_name = current_query.split('"')[1] if '"' in current_query else current_query.split()[0]
                
                # filter out grounding API
                final_urls = set()
                for url in urls:
                    if "vertexaisearch" in url:
                        continue
                    final_urls.add(url)
                
                # also find direct URLs not in markdown
                direct_urls = re.findall(r'https?://[a-zA-Z0-9./\-_]+', text)
                for url in direct_urls:
                    if "vertexaisearch" in url:
                        continue
                    final_urls.add(url)

                if company_name in results:
                    results[company_name].extend(list(final_urls))
                    
                current_query = None
                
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

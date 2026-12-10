import json

input_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_batch_extra_2.json'
output_file = '/Users/1004276/Downloads/intranetDomain/docs/flow-map/missing_urls_extra_2.json'

with open(input_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

results = []

for item in data:
    company_name = item['name']
    results.append({
        "company": company_name,
        "policy_urls": []
    })

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Saved empty policy_urls.")

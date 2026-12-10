import json
import urllib.request
import urllib.parse
from html.parser import HTMLParser

class DDGParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            for name, value in attrs:
                if name == 'href' and value.startswith('//duckduckgo.com/l/?uddg='):
                    url = urllib.parse.unquote(value.split('uddg=')[1].split('&')[0])
                    self.urls.append(url)

def search_ddg(query):
    url = 'https://html.duckduckgo.com/html/?q=' + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        html = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
        parser = DDGParser()
        parser.feed(html)
        return parser.urls
    except Exception as e:
        return []

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_8.json', 'r') as f:
    data = json.load(f)

results = []
for idx, item in enumerate(data):
    domain = item['domain']
    company = item['company']
    query = f"site:{domain} 개인정보처리방침"
    urls = search_ddg(query)
    
    policy_url = None
    for u in urls:
        if domain in u:
            policy_url = u
            break
            
    results.append({
        "company": company,
        "policy_url": policy_url
    })
    print(f"[{idx+1}/{len(data)}] {company} ({domain}) -> {policy_url}")

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_8.json', 'w') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done.")

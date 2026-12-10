import json
import urllib.request
import urllib.parse
import time
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_3.json', 'r') as f:
    data = json.load(f)

def search_ddg(query):
    try:
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        html = urllib.request.urlopen(req, context=ctx).read().decode('utf-8')
        urls = []
        # ddg html result links are like <a class="result__snippet" href="...url..."
        for line in html.split('href="'):
            part = line.split('"', 1)[0]
            if part.startswith('http') and not 'duckduckgo.com' in part:
                urls.append(part)
            elif part.startswith('//duckduckgo.com/l/?uddg='):
                try:
                    u = urllib.parse.unquote(part.split('uddg=')[1].split('&')[0])
                    urls.append(u)
                except:
                    pass
        return urls[:5]
    except Exception as e:
        print(f"Error {query}: {e}")
        return []

results = []
for item in data:
    company = item['company']
    domain = item['domain']
    query = f"{company} 개인정보처리방침 site:{domain}"
    urls = search_ddg(query)
    
    if not urls:
        query2 = f"{company} 개인정보처리방침"
        urls = search_ddg(query2)
        
    valid_urls = [u for u in urls if domain in u or "privacy" in u.lower() or "policy" in u.lower() or "rule" in u.lower()]
    if not valid_urls:
        valid_urls = urls[:2] # fallback
        
    clean_urls = list(set(valid_urls))
    
    results.append({
        "company": company,
        "policy_urls": clean_urls
    })
    print(f"Processed {company}: {clean_urls}")
    time.sleep(1)

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_multi_3.json', 'w') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

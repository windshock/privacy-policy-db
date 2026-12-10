import json
import urllib.request
import urllib.parse
from bs4 import BeautifulSoup
import ssl
import re

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

with open("/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_6.json", "r", encoding="utf-8") as f:
    companies = json.load(f)

results = []

def find_privacy_link(domain):
    urls_to_try = [f"https://www.{domain}", f"https://{domain}", f"http://www.{domain}", f"http://{domain}"]
    for url in urls_to_try:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
            with urllib.request.urlopen(req, context=ctx, timeout=5) as response:
                html = response.read().decode('utf-8', errors='ignore')
                soup = BeautifulSoup(html, "html.parser")
                for a in soup.find_all("a", href=True):
                    text = a.get_text().strip().replace(" ", "")
                    href = a['href']
                    if "개인정보" in text or "privacy" in text.lower() or "policy" in text.lower():
                        if href.startswith('javascript:'):
                            # Sometimes it's javascript:openPrivacy() etc, skip or try to extract
                            continue
                        if href.startswith('http'):
                            return href
                        elif href.startswith('//'):
                            return "https:" + href
                        else:
                            return urllib.parse.urljoin(url, href)
        except Exception as e:
            pass
    return None

for i, c in enumerate(companies):
    domain = c["domain"]
    policy_url = find_privacy_link(domain)
    print(f"[{i+1}/{len(companies)}] {c['company']} ({domain}): {policy_url}")
    results.append({
        "company": c["company"],
        "policy_url": policy_url
    })

with open("/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_6.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Done")

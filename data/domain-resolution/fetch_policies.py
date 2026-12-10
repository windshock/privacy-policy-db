import json
import os
import urllib.request
import urllib.parse
import ssl
import re

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

with open('/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_2.json', 'r') as f:
    companies = json.load(f)

out_dir = '/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policies'
os.makedirs(out_dir, exist_ok=True)

def get_policy(domain):
    try:
        url = f"http://{domain}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        html = urllib.request.urlopen(req, context=ctx, timeout=5).read().decode('utf-8', errors='ignore')
        
        policy_url = None
        # Look for <a href="...">개인정보처리방침</a>
        matches = re.findall(r'<a[^>]+href=[\'"]([^\'"]+)[\'"][^>]*>([^<]*)</a>', html, re.IGNORECASE)
        for href, text in matches:
            t = text.replace(" ", "")
            if "개인정보" in t and "방침" in t:
                policy_url = urllib.parse.urljoin(url, href)
                break
                
        if not policy_url:
            return None
            
        req = urllib.request.Request(policy_url, headers={'User-Agent': 'Mozilla/5.0'})
        policy_html = urllib.request.urlopen(req, context=ctx, timeout=5).read().decode('utf-8', errors='ignore')
        
        # Strip HTML tags
        text = re.sub(r'<[^>]+>', '\n', policy_html)
        text = re.sub(r'\n+', '\n', text)
        return text.strip()
    except Exception as e:
        print(f"Error fetching {domain}: {e}")
        return None

for c in companies:
    comp_name = c['company']
    domain = c['domain']
    out_file = os.path.join(out_dir, f"{comp_name}.txt")
    
    if os.path.exists(out_file):
        continue
        
    print(f"Processing {comp_name} ({domain})...")
    text = get_policy(domain)
    
    if text:
        with open(out_file, 'w') as f:
            f.write(text)
            print(f"Saved policy for {comp_name}.")
    else:
        print(f"Could not find policy for {comp_name}.")

print("Done.")

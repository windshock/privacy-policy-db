import json
import urllib.request
import urllib.parse
import re
import time
import ssl
from bs4 import BeautifulSoup

def search_privacy_policy(company, domain):
    # Try Google search via requests (might be blocked, let's use duckduckgo)
    query = f"site:{domain} 개인정보처리방침"
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, context=ctx, timeout=10) as response:
            html = response.read()
            soup = BeautifulSoup(html, 'html.parser')
            for a in soup.find_all('a', class_='result__snippet'):
                href = a.get('href')
                if href and 'uddg=' in href:
                    real_url = urllib.parse.unquote(href.split('uddg=')[1].split('&')[0])
                    if domain in real_url:
                        return real_url
    except Exception as e:
        print(f"Error searching for {company}: {e}")
    
    # Try bing
    query = f"site:{domain} 개인정보처리방침"
    url = f"https://www.bing.com/search?q={urllib.parse.quote(query)}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, context=ctx, timeout=10) as response:
            html = response.read()
            soup = BeautifulSoup(html, 'html.parser')
            for a in soup.find_all('a'):
                href = a.get('href')
                if href and href.startswith('http') and domain in href and 'privacy' in href.lower():
                    return href
                if href and href.startswith('http') and domain in href and 'policy' in href.lower():
                    return href
    except Exception as e:
        pass
        
    return None

def main():
    input_file = '/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_10.json'
    output_file = '/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/url_batch_10.json'
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    results = []
    for item in data:
        company = item['company']
        domain = item['domain']
        print(f"Searching for {company} ({domain})...")
        policy_url = search_privacy_policy(company, domain)
        print(f"Result: {policy_url}")
        results.append({
            "company": company,
            "policy_url": policy_url
        })
        time.sleep(1) # Be nice to search engines
        
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
        
if __name__ == "__main__":
    main()

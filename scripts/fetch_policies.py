import json
import os
import requests
from bs4 import BeautifulSoup
import time
from duckduckgo_search import DDGS

BATCH_FILE = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policy_batch_7.json"
OUT_DIR = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policies"

os.makedirs(OUT_DIR, exist_ok=True)

def process_company(company_info, ddgs):
    company_name = company_info['company']
    out_path = os.path.join(OUT_DIR, f"{company_name}.txt")
    
    if os.path.exists(out_path):
        print(f"Skipping {company_name}, already exists")
        return
        
    query = f'"{company_name}" 개인정보처리방침'
    
    # Try searching
    try:
        results = list(ddgs.text(query, max_results=3))
        if not results:
            print(f"[{company_name}] No URLs found")
            return
            
        target_url = results[0]['href']
        print(f"[{company_name}] Found URL: {target_url}")
        
        # Fetch content
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        res = requests.get(target_url, headers=headers, timeout=10)
        res.raise_for_status()
        
        soup = BeautifulSoup(res.text, 'html.parser')
        text = soup.get_text(separator='\n', strip=True)
        
        if '개인정보' not in text or ('책임자' not in text and '담당자' not in text):
            print(f"[{company_name}] Invalid policy content (No privacy officer/manager found). Skipping.")
            return
            
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(text)
            
        print(f"[{company_name}] Successfully saved policy")
        
    except Exception as e:
        print(f"[{company_name}] Error: {e}")

def main():
    with open(BATCH_FILE, 'r', encoding='utf-8') as f:
        companies = json.load(f)
        
    with DDGS() as ddgs:
        for c in companies:
            process_company(c, ddgs)
            time.sleep(2)

if __name__ == "__main__":
    main()

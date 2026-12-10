import json
import os
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

INPUT_FILE = "/Users/1004276/Downloads/privacy-policy-db/docs/flow-map/missing_urls_giants.json"
OUT_DIR = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policies"

os.makedirs(OUT_DIR, exist_ok=True)

with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    companies = json.load(f)

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
}

def process_company(item):
    name = item.get('company', 'Unknown')
    urls = item.get('policy_urls', [])
    
    if not urls or not isinstance(urls, list) or len(urls) == 0:
        return
        
    out_path = os.path.join(OUT_DIR, f"{name}.txt")
    if os.path.exists(out_path):
        return
        
    url = urls[0]
    
    if not url.startswith('http'):
        return
        
    try:
        res = requests.get(url, headers=headers, timeout=10, verify=False)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        text = soup.get_text(separator='\n', strip=True)
        
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(text)
        print(f"[성공] {name}")
    except Exception as e:
        print(f"[실패] {name}: {e}")

print(f"총 {len(companies)}개 핵심 자이언트 기업 방침 스크래핑을 시작합니다...")

with ThreadPoolExecutor(max_workers=10) as executor:
    executor.map(process_company, companies)

print("다운로드 완료!")

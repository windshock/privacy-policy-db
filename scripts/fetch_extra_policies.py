import json
import os
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

INPUT_FILE = "/Users/1004276/Downloads/privacy-policy-db/docs/flow-map/master_missing_urls.json"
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
    
    # URL이 아예 없는 경우는 스킵
    if not urls or not isinstance(urls, list) or len(urls) == 0:
        return
        
    # 이미 다운받은 파일이 있으면 스킵
    out_path = os.path.join(OUT_DIR, f"{name}.txt")
    if os.path.exists(out_path):
        return
        
    url = urls[0]
    
    # URL 형식이 아니면 스킵
    if not url.startswith('http'):
        return
        
    try:
        res = requests.get(url, headers=headers, timeout=10, verify=False)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        text = soup.get_text(separator='\n', strip=True)
        
        # 내용이 너무 짧으면 에러 페이지일 수 있으나 일단 저장
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(text)
        print(f"[성공] {name}")
    except Exception as e:
        print(f"[실패] {name}: {e}")

print(f"총 {len(companies)}개 기업의 URL에서 방침 스크래핑을 시작합니다...")

with ThreadPoolExecutor(max_workers=20) as executor:
    executor.map(process_company, companies)

print("다운로드 완료!")

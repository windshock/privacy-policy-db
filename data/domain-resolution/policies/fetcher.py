import requests
from bs4 import BeautifulSoup
import urllib.parse
import os
import sys

companies = [
    ("주식회사 화승인더스트리", "https://www.hwaseung.co.kr"),
    ("주식회사 후후앤컴퍼니", "https://www.whowho.co.kr"),
    ("주식회사 휴스틸", "http://www.husteel.com"),
    ("줌인터넷", "https://zum.com"),
    ("충북대학교병원", "https://www.cbnuh.or.kr"),
    ("캠시스", "http://www.cammsys.net"),
    ("케이비아이메탈 (주)", "http://www.kbimetal.co.kr"),
    ("케이쓰리아이", "https://k3i.co.kr"),
    ("케이씨텍", "https://www.kctech.com"),
    ("케이에스아이", "http://www.ksikorea.com")
]

output_dir = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policies"
os.makedirs(output_dir, exist_ok=True)

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

def get_privacy_text(name, url):
    try:
        res = requests.get(url, headers=headers, timeout=10)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        
        privacy_link = None
        for a in soup.find_all('a', href=True):
            text = a.get_text(strip=True).replace(' ', '')
            if '개인정보' in text or 'privacy' in a['href'].lower():
                privacy_link = a['href']
                break
        
        if not privacy_link:
            print(f"[{name}] Could not find privacy policy link on {url}")
            return False
            
        full_url = urllib.parse.urljoin(url, privacy_link)
        print(f"[{name}] Found privacy policy link: {full_url}")
        
        res_priv = requests.get(full_url, headers=headers, timeout=10)
        res_priv.raise_for_status()
        soup_priv = BeautifulSoup(res_priv.text, 'html.parser')
        
        # Remove script and style elements
        for script in soup_priv(["script", "style"]):
            script.extract()
            
        text = soup_priv.get_text(separator='\n', strip=True)
        
        if len(text) < 100:
            print(f"[{name}] Extracted text too short, might be empty or client-side rendered.")
            return False
            
        with open(os.path.join(output_dir, f"{name}.txt"), "w", encoding="utf-8") as f:
            f.write(text)
            
        print(f"[{name}] Successfully saved.")
        return True
    except Exception as e:
        print(f"[{name}] Error: {e}")
        return False

for name, url in companies:
    get_privacy_text(name, url)

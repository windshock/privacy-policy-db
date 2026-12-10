import os
from bs4 import BeautifulSoup

files = {
    "메가존클라우드": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/17/content.md",
    "모트렉스 주식회사": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/35/content.md",
    "무림P&P": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/36/content.md",
    "미래나노텍 주식회사": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/37/content.md",
    "미원스페셜티케미칼주식회사": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/38/content.md",
    "미창석유공업(주)": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/39/content.md",
    "보령": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/40/content.md",
    "부산디지털대학교": "/Users/1004276/.gemini/antigravity-cli/brain/84779549-087e-4588-8869-19eca1afd743/.system_generated/steps/41/content.md"
}

out_dir = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policies"
os.makedirs(out_dir, exist_ok=True)

for company, path in files.items():
    with open(path, 'r', encoding='utf-8') as f:
        html = f.read()
    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text(separator='\n', strip=True)
    out_path = os.path.join(out_dir, f"{company}.txt")
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(text)
    print(f"Saved {company}")

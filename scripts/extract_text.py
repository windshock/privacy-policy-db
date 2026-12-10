import os
import re

files = {
    "분당서울대학교병원": "/Users/1004276/.gemini/antigravity-cli/brain/1537cf66-a0f5-42d1-9177-19482e3f230c/.system_generated/steps/33/content.md",
    "비누랩스": "/Users/1004276/.gemini/antigravity-cli/brain/1537cf66-a0f5-42d1-9177-19482e3f230c/.system_generated/steps/34/content.md",
    "빗썸코리아": "/Users/1004276/.gemini/antigravity-cli/brain/1537cf66-a0f5-42d1-9177-19482e3f230c/.system_generated/steps/35/content.md",
    "삼성바이오로직스 주식회사": "/Users/1004276/.gemini/antigravity-cli/brain/1537cf66-a0f5-42d1-9177-19482e3f230c/.system_generated/steps/36/content.md"
}

out_dir = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policies"
os.makedirs(out_dir, exist_ok=True)

for name, path in files.items():
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    
    if "---" in html:
        html = html.split("---", 1)[1]
        
    text = re.sub(r'<[^>]+>', ' ', html)
    text = re.sub(r'\s+', ' ', text).strip()
    
    with open(f"{out_dir}/{name}.txt", "w", encoding="utf-8") as f:
        f.write(text)
    
    print(f"{name}: {len(text)} chars")
    
    # Let's print out the first 50 chars so I can use write_to_file from the agent
    print(f"---{name}---")
    print(text[:200])

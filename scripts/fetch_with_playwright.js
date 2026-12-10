const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const inputFile = process.argv[2];
if (!inputFile || !fs.existsSync(inputFile)) {
  console.error("Please provide a valid input JSON file.");
  process.exit(1);
}

const data = JSON.parse(fs.readFileSync(inputFile, 'utf8'));
const targets = data.map(d => ({
  name: d.company,
  url: (d.policy_urls && d.policy_urls.length > 0) ? d.policy_urls[0] : null
})).filter(t => t.url);

(async () => {
  console.log(`브라우저(Playwright)를 가동하여 ${targets.length}개 대상 수집을 시작합니다...`);
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ ignoreHTTPSErrors: true });
  
  for (const t of targets) {
    const page = await context.newPage();
    try {
      console.log(`${t.name} 접속 시도: ${t.url}`);
      await page.goto(t.url, { timeout: 15000, waitUntil: 'domcontentloaded' });
      
      // 동적 렌더링을 위한 대기
      await page.waitForTimeout(3000);
      
      let text = await page.evaluate(() => document.body.innerText);
      
      // 1차 검증 (엄격한 기준)
      let isValid = text.includes('보호책임') || text.includes('보호담당');
      
      // 만약 방침이 아닌 메인 홈페이지에 접속했다면, "개인정보" 링크를 찾아 클릭 시도
      if (!isValid) {
        console.log(`[${t.name}] 메인 페이지 감지됨. '개인정보처리방침' 링크 탐색 중...`);
        try {
          const privacyLink = page.locator('a:has-text("개인정보"), a:has-text("Privacy")').first();
          if (await privacyLink.count() > 0) {
            await privacyLink.click({ timeout: 5000 });
            await page.waitForTimeout(3000);
            text = await page.evaluate(() => document.body.innerText);
            isValid = text.includes('보호책임') || text.includes('보호담당');
          }
        } catch (e) {
          // 링크 클릭 실패 시 무시
        }
      }
      
      if (!isValid) {
        throw new Error("Invalid policy content (No privacy officer/manager found even after link search).");
      }
      
      fs.writeFileSync(
        path.join(__dirname, '../data/domain-resolution/policies', `${t.name}.txt`), 
        text, 
        'utf8'
      );
      console.log(`[성공] ${t.name}`);
    } catch (err) {
      console.log(`[실패] ${t.name}: ${err.message}`);
    }
    await page.close();
  }
  
  await browser.close();
})();

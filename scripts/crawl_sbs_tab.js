const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = '/Users/1004276/Downloads/privacy-policy-db';
const policyPath = path.join(repoDir, 'data/domain-resolution/policies/(주) 에스비에스.txt');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const url = 'https://www.sbs.co.kr/privacy/sbs/index.html';
  console.log(`Navigating to SBS terms portal: ${url}`);
  try {
    await page.goto(url, { waitUntil: 'networkidle', timeout: 25000 });
    await page.waitForTimeout(3000);

    // Click the "SBS 홈페이지" tab to reveal membership terms
    // We target anchor containing text "SBS 홈페이지" exactly (not "SBS 홈페이지 어린이용")
    const tabLocator = page.locator('a:text("SBS 홈페이지")');
    if (await tabLocator.count() > 0) {
      console.log('Found "SBS 홈페이지" tab. Clicking...');
      await tabLocator.click();
      await page.waitForTimeout(3000);
    } else {
      console.log('Tab "SBS 홈페이지" not found.');
    }

    const text = await page.evaluate(() => document.body ? document.body.innerText : '');
    console.log(`Length: ${text.length} chars`);
    
    // Save updated text
    fs.writeFileSync(policyPath, `COMPANY: (주) 에스비에스\nSOURCE URL: ${url}#homepage\n\n${text}`, 'utf8');
    console.log('SUCCESS. Saved SBS Homepage policy text.');
  } catch (e) {
    console.error(`Error: ${e.message}`);
  } finally {
    await browser.close();
  }
})();

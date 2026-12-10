const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = '/Users/1004276/Downloads/privacy-policy-db';
const policyPath = path.join(repoDir, 'data/domain-resolution/policies/(주) 에스비에스.txt');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const url = 'https://www.sbs.co.kr/privacy/home/index.html';
  console.log(`Navigating directly to SBS Homepage terms: ${url}`);
  try {
    await page.goto(url, { waitUntil: 'networkidle', timeout: 25000 });
    await page.waitForTimeout(3000);
    const text = await page.evaluate(() => document.body ? document.body.innerText : '');
    console.log(`Length: ${text.length} chars`);
    
    // Save updated text
    fs.writeFileSync(policyPath, `COMPANY: (주) 에스비에스\nSOURCE URL: ${url}\n\n${text}`, 'utf8');
    console.log('SUCCESS. Saved SBS Homepage membership terms.');
  } catch (e) {
    console.error(`Error: ${e.message}`);
  } finally {
    await browser.close();
  }
})();

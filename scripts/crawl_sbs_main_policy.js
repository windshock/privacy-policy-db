const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = '/Users/1004276/Downloads/privacy-policy-db';
const policyPath = path.join(repoDir, 'data/domain-resolution/policies/(주) 에스비에스.txt');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const url = 'https://www.sbs.co.kr/main/policy/privacy';
  console.log(`Navigating to: ${url}`);
  try {
    await page.goto(url, { waitUntil: 'networkidle', timeout: 25000 });
    await page.waitForTimeout(3000);
    const text = await page.evaluate(() => document.body ? document.body.innerText : '');
    console.log(`Length: ${text.length} chars`);
    
    // Check if it contains keywords like 수탁 or 위탁
    if (text.includes('수탁') || text.includes('위탁')) {
      fs.writeFileSync(policyPath, `COMPANY: (주) 에스비에스\nSOURCE URL: ${url}\n\n${text}`, 'utf8');
      console.log('SUCCESS. Saved SBS policy to file.');
    } else {
      console.log('Keywords not found in retrieved page.');
    }
  } catch (e) {
    console.error(`Error: ${e.message}`);
  } finally {
    await browser.close();
  }
})();

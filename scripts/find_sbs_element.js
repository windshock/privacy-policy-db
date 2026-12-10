const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const url = 'https://www.sbs.co.kr/privacy/sbs/index.html';
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(3000);
  
  const outer = await page.evaluate(() => {
    const el = Array.from(document.querySelectorAll('a, li, button, span')).find(x => x.innerText.trim() === 'SBS 홈페이지');
    return el ? el.outerHTML : 'NOT FOUND';
  });
  console.log('Outer HTML of the element:', outer);
  await browser.close();
})();

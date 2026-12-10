const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const url = 'https://www.sbs.co.kr/privacy/sbs/index.html';
  console.log(`Navigating to: ${url}`);
  try {
    await page.goto(url, { waitUntil: 'networkidle', timeout: 25000 });
    await page.waitForTimeout(3000);
    
    // Find all links (a tags) and their text
    const links = await page.evaluate(() => {
      const anchors = Array.from(document.querySelectorAll('a'));
      return anchors.map(a => ({ text: a.innerText.trim(), href: a.href }));
    });
    
    console.log('Links found on the page:');
    console.log(JSON.stringify(links, null, 2));
  } catch (e) {
    console.error(`Error: ${e.message}`);
  } finally {
    await browser.close();
  }
})();

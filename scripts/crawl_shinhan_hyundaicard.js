const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = '/Users/1004276/Downloads/privacy-policy-db';
const policiesDir = path.join(repoDir, 'data/domain-resolution/policies');

async function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

(async () => {
  console.log('Starting custom crawler for Shinhan Bank & Hyundai Card...');
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });

  // 1. Crawl Shinhan Bank
  console.log('\n--- Crawling Shinhan Bank ---');
  let shinhanCombinedText = 'COMPANY: 신한은행\n';
  
  try {
    const page = await context.newPage();
    
    // 1-1. Shinhan Bank 위탁 현황
    const url1 = 'https://www.shinhan.com/hpe/index.jsp#050404010300';
    console.log(`Navigating to Shinhan Bank 위탁: ${url1}`);
    await page.goto(url1, { waitUntil: 'networkidle', timeout: 25000 });
    await delay(4000); // Allow extra time for hashes/frames to load
    const text1 = await page.evaluate(() => document.body ? document.body.innerText : '');
    shinhanCombinedText += `\n[신한은행 개인정보 처리위탁 현황]\nSOURCE URL: ${url1}\n\n${text1}\n`;
    console.log(`Loaded ${text1.length} chars from 위탁.`);

    // 1-2. Shinhan Bank 재위탁 현황
    const url2 = 'https://www.shinhan.com/hpe/index.jsp#050404011700';
    console.log(`Navigating to Shinhan Bank 재위탁: ${url2}`);
    await page.goto(url2, { waitUntil: 'networkidle', timeout: 25000 });
    await delay(4000);
    const text2 = await page.evaluate(() => document.body ? document.body.innerText : '');
    shinhanCombinedText += `\n[신한은행 개인정보 재위탁 현황]\nSOURCE URL: ${url2}\n\n${text2}\n`;
    console.log(`Loaded ${text2.length} chars from 재위탁.`);
    
    fs.writeFileSync(path.join(policiesDir, '신한은행.txt'), shinhanCombinedText, 'utf8');
    console.log('Saved combined Shinhan Bank policy.');
    await page.close();
  } catch (err) {
    console.error(`Error crawling Shinhan Bank: ${err.message}`);
  }

  // 2. Crawl Hyundai Card
  console.log('\n--- Crawling Hyundai Card ---');
  try {
    const page = await context.newPage();
    const url3 = 'https://www.hyundaicard.com/cpu/ug/CPUUG2001_06.hc?rglnClsfCd=3';
    console.log(`Navigating to Hyundai Card: ${url3}`);
    await page.goto(url3, { waitUntil: 'networkidle', timeout: 25000 });
    await delay(4000);
    
    // Hyundai Card page may have iframe or hidden elements, get the full innerText
    const text3 = await page.evaluate(() => document.body ? document.body.innerText : '');
    const hyundaiText = `COMPANY: 현대카드\nSOURCE URL: ${url3}\n\n${text3}`;
    
    fs.writeFileSync(path.join(policiesDir, '현대카드.txt'), hyundaiText, 'utf8');
    console.log(`Saved Hyundai Card policy (${text3.length} chars).`);
    await page.close();
  } catch (err) {
    console.error(`Error crawling Hyundai Card: ${err.message}`);
  }

  await browser.close();
  console.log('\nCustom crawling finished.');
})();

const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = '/Users/1004276/Downloads/privacy-policy-db';
const policiesDir = path.join(repoDir, 'data/domain-resolution/policies');

const targetMappings = [
  { company: "(주) 이마트_1", url: "https://eapp.emart.com/member/personal_info.do" },
  { company: "(주) 이마트_2", url: "https://member.ssg.com/comm/privacy/intgInfo.ssg?site=small" },
  { company: "(주) 이마트_3", url: "https://member.ssg.com/comm/privacy/intgInfo.ssg?site=small" },
  { company: "(주) 에스비에스", url: "https://www.sbs.co.kr/privacy/sbs/index.html" },
  { company: "(주) 유한양행_3", url: "https://www.yuhan.co.kr/Utility/Privacy/" },
  { company: "(주)다우기술", url: "https://m.daou.co.kr/ko/guide/privacy" },
  { company: "(주)녹십자웰빙", url: "https://www.greencrosswb.com/m/other/privacy.asp" }
];

async function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

(async () => {
  console.log(`Starting targeted crawl for ${targetMappings.length} user-provided URLs...`);
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });

  let successCount = 0;

  for (const target of targetMappings) {
    const { company, url } = target;
    console.log(`\n[${company}] Navigating to: ${url}`);
    const page = await context.newPage();
    
    try {
      await page.goto(url, { waitUntil: 'networkidle', timeout: 25000 });
      await delay(4000); // Allow extra time for AJAX/frames

      // Try to expand tabs or click "보기" to reveal tables if any
      const selectors = [
        'a:has-text("보기")', 'button:has-text("보기")',
        'a:has-text("수탁")', 'button:has-text("수탁")',
        'a:has-text("위탁")', 'button:has-text("위탁")'
      ];
      for (const sel of selectors) {
        try {
          const locator = page.locator(sel).first();
          if (await locator.count() > 0 && await locator.isVisible()) {
            console.log(`[${company}] Clicking: "${sel}"`);
            await locator.click({ timeout: 3000 });
            await delay(2000);
          }
        } catch {}
      }

      const text = await page.evaluate(() => document.body ? document.body.innerText : '');
      if (text && text.length > 500) {
        const policyPath = path.join(policiesDir, `${company}.txt`);
        fs.writeFileSync(policyPath, `COMPANY: ${company}\nSOURCE URL: ${url}\n\n${text}`, 'utf8');
        console.log(`[${company}] SUCCESS. Saved ${text.length} chars.`);
        successCount++;
      } else {
        console.log(`[${company}] Text too short (${text ? text.length : 0} chars).`);
      }

    } catch (e) {
      console.error(`[${company}] Failed: ${e.message}`);
    } finally {
      await page.close();
    }
  }

  await browser.close();
  console.log(`\nCrawl finished. Processed ${successCount} files.`);
})();

const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = path.join(__dirname, '..');
const targetsPath = '/Users/1004276/.gemini/antigravity-cli/brain/ba485e13-1006-44c8-80d1-27232409eac2/scratch/corrected_targets_round2.json';
const policiesDir = path.join(repoDir, 'data/domain-resolution/policies');

async function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

(async () => {
  if (!fs.existsSync(targetsPath)) {
    console.error("Targets file not found.");
    process.exit(1);
  }

  const targets = JSON.parse(fs.readFileSync(targetsPath, 'utf8'));

  console.log(`Starting Advanced JS-Click Crawling for ${targets.length} targets (Round 2)...`);
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });

  let successCount = 0;

  for (const item of targets) {
    const company = item.company;
    const startUrl = item.policy_urls[0];
    
    console.log(`\n[${company}] Connecting to: ${startUrl}`);
    const page = await context.newPage();
    
    try {
      await page.goto(startUrl, { waitUntil: 'load', timeout: 25000 });
      await delay(3500);

      // Search for privacy policy link if it's a root domain
      const isHomepage = startUrl.replace(/https?:\/\/(www\.)?/, '').replace(/\/$/, '').split('/').length <= 1 || 
                         startUrl.includes('cjonstyle.com') || startUrl.includes('kctv.co.kr');
      
      if (isHomepage && !startUrl.includes('/privacy') && !startUrl.includes('/Privacy')) {
        console.log(`[${company}] Searching for privacy link on homepage...`);
        const linkLocator = page.locator('a:has-text("개인정보"), a:has-text("Privacy"), a:has-text("처리방침")').first();
        
        if (await linkLocator.count() > 0 && await linkLocator.isVisible()) {
          const href = await linkLocator.getAttribute('href') || '';
          console.log(`[${company}] Found privacy link with href: "${href}". Clicking...`);
          
          await Promise.all([
            page.waitForNavigation({ timeout: 12000, waitUntil: 'load' }).catch(() => {}),
            linkLocator.click({ timeout: 5000 })
          ]);
          await delay(3500);
        }
      }

      // Now click dynamic details/subsections (e.g. "상세", "위탁", "수탁", "현황")
      const selectors = [
        'a:has-text("상세")', 'button:has-text("상세")',
        'a:has-text("보기")', 'button:has-text("보기")',
        'a:has-text("수탁")', 'button:has-text("수탁")',
        'a:has-text("위탁")', 'button:has-text("위탁")',
        'a:has-text("현황")', 'button:has-text("현황")',
        'a:has-text("리스트")', 'button:has-text("리스트")'
      ];

      for (const sel of selectors) {
        try {
          const locator = page.locator(sel).first();
          if (await locator.count() > 0 && await locator.isVisible()) {
            console.log(`[${company}] Click detail element: "${sel}"`);
            await locator.click({ timeout: 3000 });
            await delay(2000);
          }
        } catch (clickErr) {
          // Ignore
        }
      }

      const text = await page.evaluate(() => document.body ? document.body.innerText : '');
      if (text && text.length > 500) {
        const policyPath = path.join(policiesDir, `${company}.txt`);
        fs.writeFileSync(policyPath, `COMPANY: ${company}\nSOURCE URL: ${page.url()}\n\n${text}`, 'utf8');
        console.log(`[${company}] SUCCESS. Saved ${text.length} chars.`);
        successCount++;
      } else {
        console.log(`[${company}] Failed. Text content too short (${text ? text.length : 0} chars).`);
      }

    } catch (e) {
      console.error(`[${company}] Crawl failed: ${e.message}`);
    } finally {
      await page.close();
    }
  }

  await browser.close();
  console.log(`\nRound 2 Crawl completed. Successfully saved: ${successCount} files.`);
})();

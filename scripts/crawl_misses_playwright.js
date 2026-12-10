const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = path.join(__dirname, '..');
const missesPath = '/Users/1004276/.gemini/antigravity-cli/brain/ba485e13-1006-44c8-80d1-27232409eac2/scratch/potential_extractor_misses.json';
const emailsPath = path.join(repoDir, 'data/domain-resolution/emails.json');
const resultsPath = path.join(repoDir, 'data/domain-resolution/results.json');
const policiesDir = path.join(repoDir, 'data/domain-resolution/policies');

async function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

(async () => {
  if (!fs.existsSync(missesPath)) {
    console.error("Misses file not found.");
    process.exit(1);
  }

  const misses = JSON.parse(fs.readFileSync(missesPath, 'utf8'));
  const emails = fs.existsSync(emailsPath) ? JSON.parse(fs.readFileSync(emailsPath, 'utf8')) : [];
  const results = fs.existsSync(resultsPath) ? JSON.parse(fs.readFileSync(resultsPath, 'utf8')) : [];

  // Create lookup map for URLs
  const urlMap = new Map();
  for (const e of emails) {
    if (e.company && e.source_url) {
      urlMap.set(e.company.trim(), e.source_url);
    }
  }
  for (const r of results) {
    if (r.company && r.source_url) {
      urlMap.set(r.company.trim(), r.source_url);
    }
  }

  console.log(`Starting advanced crawling for ${misses.length} companies...`);
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });

  let successCount = 0;

  for (const item of misses) {
    const company = item.company;
    const url = urlMap.get(company) || urlMap.get(company.replace(/_\d+$/, ''));
    if (!url) {
      console.log(`[${company}] No URL mapped. Skipping.`);
      continue;
    }

    const policyPath = path.join(policiesDir, `${company}.txt`);
    let originalLength = 0;
    if (fs.existsSync(policyPath)) {
      originalLength = fs.readFileSync(policyPath, 'utf8').length;
    }

    console.log(`\n[${company}] Navigating to: ${url}`);
    const page = await context.newPage();
    try {
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 15000 });
      await delay(2000);

      // Search and click relevant links/buttons that suggest "상세보기", "수탁", "위탁", "리스트"
      const selectors = [
        'a:has-text("상세")', 'button:has-text("상세")',
        'a:has-text("보기")', 'button:has-text("보기")',
        'a:has-text("수탁")', 'button:has-text("수탁")',
        'a:has-text("위탁")', 'button:has-text("위탁")',
        'a:has-text("현황")', 'button:has-text("현황")',
        'a:has-text("리스트")', 'button:has-text("리스트")'
      ];

      let clickedAny = false;
      for (const sel of selectors) {
        try {
          const locator = page.locator(sel).first();
          if (await locator.count() > 0 && await locator.isVisible()) {
            console.log(`[${company}] Found clickable element: "${sel}". Clicking...`);
            await locator.click({ timeout: 3000 });
            await delay(2000);
            clickedAny = true;
          }
        } catch (clickErr) {
          // Ignore click failure and try next
        }
      }

      const text = await page.evaluate(() => document.body ? document.body.innerText : '');
      if (text && text.length > 500) {
        fs.writeFileSync(policyPath, `COMPANY: ${company}\nSOURCE URL: ${url}\n\n${text}`, 'utf8');
        const newLength = text.length;
        console.log(`[${company}] SUCCESS. Length changed: ${originalLength} -> ${newLength} chars.`);
        if (newLength > originalLength + 100) {
          console.log(`[${company}] Content significantly expanded!`);
        }
        successCount++;
      } else {
        console.log(`[${company}] Extracted text too short.`);
      }

    } catch (e) {
      console.error(`[${company}] Crawling error: ${e.message}`);
    } finally {
      await page.close();
    }
  }

  await browser.close();
  console.log(`\nAdvanced crawling completed. Successfully processed ${successCount} files.`);
})();

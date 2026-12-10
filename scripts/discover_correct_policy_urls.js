const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const repoDir = '/Users/1004276/Downloads/privacy-policy-db';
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

  // Create lookup maps
  const emailMap = new Map(emails.map(e => [e.company.trim(), e]));
  const resultMap = new Map(results.map(r => [r.company.trim(), r]));

  console.log(`Starting URL Discovery & Crawling for ${misses.length} companies...`);
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });

  let correctedCount = 0;
  let successCount = 0;

  for (const item of misses) {
    const company = item.company;
    const entry = emailMap.get(company) || emailMap.get(company.replace(/_\d+$/, '')) || 
                  resultMap.get(company) || resultMap.get(company.replace(/_\d+$/, ''));
    
    if (!entry || !entry.source_url) {
      console.log(`[${company}] No URL mapped. Skipping.`);
      continue;
    }

    const startUrl = entry.source_url;
    console.log(`\n[${company}] Starting url: ${startUrl}`);
    const page = await context.newPage();
    
    try {
      await page.goto(startUrl, { waitUntil: 'domcontentloaded', timeout: 15000 });
      await delay(2000);

      let targetUrl = startUrl;
      
      // If we are on the homepage, try to find a link that points to the privacy policy page
      const isHomepage = startUrl.replace(/https?:\/\/(www\.)?/, '').replace(/\/$/, '').split('/').length <= 1;
      
      if (isHomepage) {
        console.log(`[${company}] Detected root domain. Searching for privacy link...`);
        // Find links containing "개인정보", "Privacy", "처리방침"
        const linkLocator = page.locator('a:has-text("개인정보"), a:has-text("Privacy"), a:has-text("처리방침")').first();
        
        if (await linkLocator.count() > 0) {
          const discoveredHref = await linkLocator.getAttribute('href');
          if (discoveredHref) {
            targetUrl = new URL(discoveredHref, startUrl).href;
            console.log(`[${company}] Discovered correct policy URL: ${targetUrl}`);
            
            // Update source_url in database objects
            entry.source_url = targetUrl;
            correctedCount++;
          }
        }
      }

      // Navigate to the correct target URL
      if (targetUrl !== startUrl) {
        console.log(`[${company}] Re-navigating to resolved target URL: ${targetUrl}`);
        await page.goto(targetUrl, { waitUntil: 'domcontentloaded', timeout: 15000 });
        await delay(2000);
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
            console.log(`[${company}] Found detail element: "${sel}". Clicking...`);
            await locator.click({ timeout: 3000 });
            await delay(2000);
          }
        } catch (clickErr) {
          // Ignore click failure and try next
        }
      }

      const text = await page.evaluate(() => document.body ? document.body.innerText : '');
      if (text && text.length > 500) {
        const policyPath = path.join(policiesDir, `${company}.txt`);
        fs.writeFileSync(policyPath, `COMPANY: ${company}\nSOURCE URL: ${targetUrl}\n\n${text}`, 'utf8');
        console.log(`[${company}] SUCCESS. Saved ${text.length} chars.`);
        successCount++;
      }

    } catch (e) {
      console.error(`[${company}] Error: ${e.message}`);
    } finally {
      await page.close();
    }
  }

  await browser.close();

  // Save updated databases if any URL got corrected
  if (correctedCount > 0) {
    if (fs.existsSync(emailsPath)) {
      fs.writeFileSync(emailsPath, JSON.stringify(emails, null, 2), 'utf8');
      console.log('Saved corrected URLs to emails.json.');
    }
    if (fs.existsSync(resultsPath)) {
      fs.writeFileSync(resultsPath, JSON.stringify(results, null, 2), 'utf8');
      console.log('Saved corrected URLs to results.json.');
    }
  }

  console.log(`\nURL Discovery Finished. Corrected: ${correctedCount}, Saved: ${successCount}.`);
})();

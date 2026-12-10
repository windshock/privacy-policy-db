const fs = require('fs');
const path = require('path');
const axios = require('axios');
const cheerio = require('cheerio');
const https = require('https');

// Ignore SSL/TLS certificate validation errors
const httpsAgent = new https.Agent({
  rejectUnauthorized: false
});

const axiosConfig = {
  httpsAgent,
  timeout: 5000,
  headers: {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7'
  }
};

const EMAIL_REGEX = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}/g;

function cleanEmail(email) {
  if (!email) return null;
  
  // 1. Strip out HTML and Unicode escape remnants like "u003e" or "gt;".
  let clean = email.toLowerCase().trim();
  clean = clean.replace(/u003e/g, '').replace(/gt;/g, '').replace(/lt;/g, '');
  
  // Basic validation to filter out template placeholders and common dummy emails
  if (clean.includes('example') || 
      clean.includes('domain.com') || 
      clean.includes('email.com') || 
      clean.includes('sample') || 
      clean.includes('test') ||
      clean.includes('username') ||
      clean.includes('yourdomain') ||
      clean.startsWith('yourname@') ||
      clean.startsWith('email@') ||
      clean.startsWith('abc@') ||
      clean.startsWith('w3c@')) {
    return null;
  }
  
  // 4. Do not include files (like @2x.png).
  const ext = clean.split('.').pop();
  if (['png', 'jpg', 'jpeg', 'gif', 'svg', 'css', 'js', 'pdf', 'zip', 'gz', 'tar', 'html', 'ico', 'mp4', 'mp3', 'woff', 'ttf'].includes(ext)) {
    return null;
  }
  if (clean.includes('@2x.png') || clean.includes('@3x.png') || clean.includes('@2x') || clean.includes('@3x')) {
    return null;
  }
  
  // 2. Exclude common SaaS/vendor domains (like zendesk, braze, amazon, amplitude, etc.).
  const saasDomains = [
    'zendesk.com', 'braze.com', 'amazon.com', 'amplitude.com', 'gmail.com', 'naver.com', 
    'daum.net', 'kakao.com', 'outlook.com', 'hotmail.com', 'yahoo.com', 'google.com',
    'microsoft.com', 'apple.com', 'facebook.com', 'twitter.com'
  ];
  
  // 3. Exclude registrars (gabia, hosting.kr, ibi.net, etc.).
  const registrarDomains = [
    'gabia.com', 'gabia.co.kr', 'hosting.kr', 'ibi.net', 'whois.co.kr', 
    'cafe24.com', 'doregi.com', 'namesilo.com', 'godaddy.com', 'hichina.com',
    'xinnet.com', 'aliyun.com'
  ];
  
  const allBlocked = [...saasDomains, ...registrarDomains];
  for (const block of allBlocked) {
    if (clean.endsWith('@' + block) || clean.endsWith('.' + block)) {
      return null;
    }
  }
  
  // Length filter
  if (clean.length < 5 || clean.length > 60) return null;
  
  return clean;
}

function extractEmailsFromText(text) {
  if (!text) return [];
  const matches = text.match(EMAIL_REGEX) || [];
  return matches.map(cleanEmail).filter(Boolean);
}

async function fetchPage(url) {
  try {
    const response = await axios.get(url, axiosConfig);
    return response.data;
  } catch (err) {
    if (url.startsWith('https://')) {
      try {
        const httpUrl = url.replace('https://', 'http://');
        const response = await axios.get(httpUrl, axiosConfig);
        return response.data;
      } catch (e) {}
    }
    return null;
  }
}

async function crawlDomain(domain) {
  const urlsToTry = [
    `https://www.${domain}`,
    `https://${domain}`,
    `http://www.${domain}`,
    `http://${domain}`
  ];
  
  let html = null;
  let finalBaseUrl = null;
  
  for (const url of urlsToTry) {
    html = await fetchPage(url);
    if (html && typeof html === 'string') {
      finalBaseUrl = url;
      break;
    }
  }
  
  if (!html) {
    return [];
  }
  
  const foundEmails = new Set();
  
  try {
    const $ = cheerio.load(html);
    
    // 1. Extract from footer/homepage text
    extractEmailsFromText(html).forEach(e => foundEmails.add(e));
    extractEmailsFromText($.text()).forEach(e => foundEmails.add(e));
    
    // 2. Extract from links (e.g. mailto)
    $('a[href^="mailto:"]').each((_, elem) => {
      const href = $(elem).attr('href');
      if (href) {
        const cleanEmailStr = href.replace(/^mailto:/i, '').split('?')[0].split('&')[0].trim();
        const validated = cleanEmail(cleanEmailStr);
        if (validated) {
          foundEmails.add(validated);
        }
      }
    });
    
    // 3. Find candidate subpage links
    const keywords = ['개인정보', '처리방침', '약관', '이용약관', 'privacy', 'contact', 'about', '문의', 'support', '이메일', '거부', '회사소개', 'introduce'];
    const candidates = [];
    
    $('a').each((_, elem) => {
      const href = $(elem).attr('href');
      const text = $(elem).text().trim().toLowerCase();
      if (!href) return;
      
      const matchKeyword = keywords.some(k => text.includes(k) || href.toLowerCase().includes(k));
      if (matchKeyword) {
        try {
          const absoluteUrl = new URL(href, finalBaseUrl).toString();
          candidates.push(absoluteUrl);
        } catch (e) {}
      }
    });
    
    const uniqueCandidates = [...new Set(candidates)].slice(0, 5);
    for (const subpageUrl of uniqueCandidates) {
      const subHtml = await fetchPage(subpageUrl);
      if (subHtml && typeof subHtml === 'string') {
        const sub$ = cheerio.load(subHtml);
        
        extractEmailsFromText(subHtml).forEach(e => foundEmails.add(e));
        extractEmailsFromText(sub$.text()).forEach(e => foundEmails.add(e));
        
        sub$('a[href^="mailto:"]').each((_, elem) => {
          const href = $(elem).attr('href');
          if (href) {
            const cleanEmailStr = href.replace(/^mailto:/i, '').split('?')[0].split('&')[0].trim();
            const validated = cleanEmail(cleanEmailStr);
            if (validated) {
              foundEmails.add(validated);
            }
          }
        });
      }
    }
  } catch (err) {
    console.error(`Error parsing HTML for ${domain}:`, err.message);
  }
  
  return [...foundEmails];
}

async function main() {
  const batchFile = path.join(__dirname, 'batch_4.json');
  const companies = JSON.parse(fs.readFileSync(batchFile, 'utf8'));
  
  const results = [];
  for (const c of companies) {
    console.log(`Crawling ${c.company} (${c.domain})...`);
    const emails = await crawlDomain(c.domain);
    console.log(`Found: [${emails.join(', ')}]`);
    results.push({
      company: c.company,
      domain: c.domain,
      email: emails,
      email_found: emails.length > 0
    });
  }
  
  const outFile = path.join(__dirname, 'scratch_batch4_crawl.json');
  fs.writeFileSync(outFile, JSON.stringify(results, null, 2), 'utf8');
  console.log('Crawling completed. Saved results to scratch_batch4_crawl.json');
}

main().catch(console.error);

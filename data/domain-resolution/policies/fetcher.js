const fs = require('fs');
const path = require('path');

process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';

const companies = [
    ["주식회사 화승인더스트리", "https://www.hwaseung.co.kr"],
    ["주식회사 후후앤컴퍼니", "https://www.whowho.co.kr"],
    // ["주식회사 휴스틸", "http://www.husteel.com"], // already done
    ["줌인터넷", "https://zum.com"],
    ["충북대학교병원", "https://www.cbnuh.or.kr"],
    ["캠시스", "http://www.cammsys.net"],
    ["케이비아이메탈 (주)", "http://www.kbimetal.co.kr"],
    ["케이쓰리아이", "https://k3i.co.kr"],
    ["케이씨텍", "https://www.kctech.com"],
    ["케이에스아이", "http://www.ksikorea.com"]
];

const outputDir = "/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution/policies";

async function fetchHtml(url) {
    try {
        const res = await fetch(url, { headers: { 'User-Agent': 'Mozilla/5.0' }, redirect: 'follow' });
        return await res.text();
    } catch (e) {
        return null;
    }
}

async function fetchPrivacyText(name, url) {
    try {
        const html = await fetchHtml(url);
        if (!html) {
            console.log(`[${name}] Could not fetch homepage`);
            return;
        }
        
        // Find href containing 'privacy' or matching '개인정보'
        const aRegex = /<a[^>]+href=["']([^"']+)["'][^>]*>(.*?)<\/a>/gi;
        let match;
        let privacyPath = null;
        while ((match = aRegex.exec(html)) !== null) {
            const href = match[1];
            const text = match[2].replace(/\s/g, '');
            if (href.startsWith('javascript:')) continue;
            if (href.toLowerCase().includes('search.zum.com')) continue; // Skip zum search links
            
            if (href.toLowerCase().includes('privacy') || href.toLowerCase().includes('policy') || text.includes('개인정보')) {
                privacyPath = href;
                break;
            }
        }
        
        // Fallback explicit links based on web search hints
        if (!privacyPath && name === '줌인터넷') privacyPath = 'https://zum.com/info/privacy';
        if (!privacyPath && name === '충북대학교병원') privacyPath = '/policy/privacy'; // common path
        
        if (!privacyPath) {
            console.log(`[${name}] Could not find privacy policy link on ${url}`);
            return;
        }
        
        const fullUrl = new URL(privacyPath, url).href;
        console.log(`[${name}] Found privacy policy link: ${fullUrl}`);
        
        const htmlPriv = await fetchHtml(fullUrl);
        if (!htmlPriv) {
            console.log(`[${name}] Could not fetch privacy page`);
            return;
        }
        
        // Strip html tags
        const textPriv = htmlPriv.replace(/<style[^>]*>[\s\S]*?<\/style>/gi, '')
                                 .replace(/<script[^>]*>[\s\S]*?<\/script>/gi, '')
                                 .replace(/<[^>]+>/g, ' ')
                                 .replace(/\s+/g, ' ')
                                 .trim();
                                 
        if (textPriv.length < 100) {
            console.log(`[${name}] Extracted text too short.`);
            return;
        }
        
        fs.writeFileSync(path.join(outputDir, `${name}.txt`), textPriv, 'utf-8');
        console.log(`[${name}] Successfully saved.`);
        
    } catch (e) {
        console.log(`[${name}] Error: ${e.message}`);
    }
}

async function main() {
    for (const [name, url] of companies) {
        await fetchPrivacyText(name, url);
    }
}

main();

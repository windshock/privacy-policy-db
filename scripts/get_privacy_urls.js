const https = require('https');
const http = require('http');

const companies = {
    "부산은행": "https://www.busanbank.co.kr",
    "분당서울대학교병원": "https://www.snubh.org",
    "비누랩스": "https://vinuteam.com",
    "비에이치아이주식회사": "https://www.bhi.co.kr",
    "빗썸코리아": "https://www.bithumb.com",
    "삼보모터스": "http://www.sambomotors.co.kr",
    "삼보산업(주)": "http://samboind.kr",
    "삼부토건㈜": "https://www.sambu.co.kr",
    "삼성바이오로직스 주식회사": "https://samsungbiologics.com",
    "삼성서울병원": "https://www.samsunghospital.com/home/main/index.do"
};

async function fetchUrl(url) {
    const lib = url.startsWith('https') ? https : http;
    return new Promise((resolve, reject) => {
        lib.get(url, { headers: { 'User-Agent': 'Mozilla/5.0' } }, (res) => {
            if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
                let loc = res.headers.location;
                if (!loc.startsWith('http')) loc = new URL(loc, url).href;
                return resolve(fetchUrl(loc));
            }
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => resolve({url, data}));
        }).on('error', reject);
    });
}

async function run() {
    for (const [name, url] of Object.entries(companies)) {
        try {
            const {url: finalUrl, data} = await fetchUrl(url);
            // find <a href="...">...개인정보...</a>
            const regex = /<a[^>]+href=["']([^"']+)["'][^>]*>([^<]*개인정보[^<]*)<\/a>/gi;
            let match;
            let found = false;
            while ((match = regex.exec(data)) !== null) {
                let href = match[1];
                if (!href.startsWith('javascript')) {
                    if (!href.startsWith('http')) {
                        href = new URL(href, finalUrl).href;
                    }
                    console.log(`${name}: ${href}`);
                    found = true;
                    break;
                }
            }
            if (!found) {
                console.log(`${name}: NOT FOUND`);
            }
        } catch(e) {
            console.log(`${name}: ERROR ${e.message}`);
        }
    }
}
run();

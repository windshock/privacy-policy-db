const fs = require('fs');
const path = require('path');

const parsedPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const data = JSON.parse(fs.readFileSync(parsedPath, 'utf8'));

let ghostCount = 0;
let ghostWithUrls = [];

const urlRegex = /(https?:\/\/[^\s"'()]+)/gi;

for (const p of data) {
  if (p.data_outsourcing.length === 0 && p.third_party_provision.length === 0) {
    ghostCount++;
    
    // Read original text
    const filePath = path.join(policiesDir, p.company_name + '.txt');
    // We might not have the exact filename mapping due to deepCleanCompanyName, so let's check if file exists
    // Actually, in the parsed JSON, we don't store the exact filename.
    // Let's just scan all txt files in the directory for URLs near "위탁"
  }
}

// scan all txt files
const files = fs.readdirSync(policiesDir).filter(f => f.endsWith('.txt'));
let urlsFound = [];

for (const file of files) {
  const text = fs.readFileSync(path.join(policiesDir, file), 'utf8');
  const lines = text.split('\n');
  
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.includes('위탁') || line.includes('수탁') || line.includes('제3자') || line.includes('목록')) {
      let match;
      while ((match = urlRegex.exec(line)) !== null) {
        let url = match[1];
        // filter out general urls
        if (!url.includes('kisa') && !url.includes('law.go.kr') && !url.includes('privacy.go.kr')) {
           urlsFound.push({ file, url, line: line.trim().substring(0, 50) + '...' });
        }
      }
    }
  }
}

console.log(`[분석 결과] 위탁/수탁 관련 문맥에서 발견된 외부 링크(URL) 개수: ${urlsFound.length}`);
urlsFound.slice(0, 10).forEach(u => console.log(`- [${u.file}] ${u.url}`));


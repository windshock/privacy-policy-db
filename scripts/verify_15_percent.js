const fs = require('fs');
const path = require('path');

const jsonPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const reportPath = path.join(__dirname, '../docs/flow-map/verification_report_15_percent.md');

const data = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));

// 전체에서 15% 랜덤 샘플링
const sampleSize = Math.ceil(data.length * 0.15);
const shuffled = data.sort(() => 0.5 - Math.random());
const sample = shuffled.slice(0, sampleSize);

let mdContent = `# 🔍 개인정보처리방침 파싱 결과 15% 샘플 검증 리포트\n\n`;
mdContent += `총 ${data.length}개 중 **${sampleSize}개 (15%)**를 무작위로 추출하여, 자동 추출된 데이터와 원본 텍스트의 맥락을 대조합니다.\n\n`;
mdContent += `--- \n\n`;

for (let i = 0; i < sample.length; i++) {
  const item = sample[i];
  const txtPath = path.join(policiesDir, item.source_file);
  
  mdContent += `## ${i + 1}. ${item.company_name}\n`;
  mdContent += `- **자동 추출된 위탁사**: ${item.data_outsourcing.map(o => o.trustee).join(', ') || '없음'}\n`;
  mdContent += `- **자동 추출된 제3자 제공**: ${item.third_party_provision.map(t => t.recipient).join(', ') || '없음'}\n\n`;
  
  if (fs.existsSync(txtPath)) {
    const text = fs.readFileSync(txtPath, 'utf8');
    const lines = text.split('\n');
    const snippets = [];
    
    for (let j = 0; j < lines.length; j++) {
      if (lines[j].includes('위탁') || lines[j].includes('제3자') || lines[j].includes('수탁자')) {
        if (snippets.length < 3) {
          let snippet = [];
          if (j > 0 && lines[j-1].trim()) snippet.push(`> ${lines[j-1].trim()}`);
          snippet.push(`> **${lines[j].trim()}**`);
          if (j < lines.length - 1 && lines[j+1].trim()) snippet.push(`> ${lines[j+1].trim()}`);
          snippets.push(snippet.join('\n'));
        }
      }
    }
    
    mdContent += `**[원본 텍스트 주요 문맥 (최대 3개)]**\n`;
    if (snippets.length > 0) {
      mdContent += snippets.join('\n>\n') + '\n\n';
    } else {
      mdContent += `> *위탁/제공 관련 키워드를 포함한 문장을 찾지 못했습니다.*\n\n`;
    }
  } else {
    mdContent += `> *원본 텍스트 파일을 찾을 수 없습니다.*\n\n`;
  }
  mdContent += `---\n\n`;
}

fs.writeFileSync(reportPath, mdContent, 'utf8');
console.log(`Verification report generated at: ${reportPath}`);

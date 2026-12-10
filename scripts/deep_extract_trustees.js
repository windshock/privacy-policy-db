const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const ROOT = path.join(__dirname, '..');
const POLICIES_DIR = path.join(ROOT, 'data/domain-resolution/policies');
const PARSED_V3 = path.join(ROOT, 'docs/flow-map/parsed_all_policies_v3.json');
const DEFAULT_OUT = path.join(ROOT, 'docs/flow-map/deep_extracted_trustees.json');
const TMP_DIR = path.join(ROOT, '.tmp', 'deep-extract');

fs.mkdirSync(TMP_DIR, { recursive: true });
process.env.TMPDIR = TMP_DIR;

const OUTSOURCING_HINTS = [
  '개인정보처리 위탁',
  '개인정보 처리위탁',
  '개인정보 처리 위탁',
  '개인정보의 처리 위탁',
  '개인정보 처리업무의 위탁',
  '처리업무의 위탁',
  '처리 위탁',
  '처리위탁',
  '위탁업무',
  '위탁 업무',
  '수탁자',
  '수탁업체',
  '위탁받는 자',
  '위탁받는자',
];

const NEXT_SECTION_HINTS = [
  '개인정보의 파기',
  '개인정보 파기',
  '안전성 확보',
  '정보주체와 법정대리인',
  '정보주체의 권리',
  '개인정보 보호책임자',
  '개인정보보호책임자',
  '권익침해',
  '권리구제',
  '개인정보 자동',
  '쿠키',
  '행태정보',
  '국외이전',
  '열람청구',
  '처리방침의 변경',
  '처리방침 변경',
];

const TRUSTEE_LABEL_RE = /(수탁자|수탁업체|위탁\s*업체|위탁받는\s*자|위탁\s*기관|위탁처|업체명)/;
const TASK_LABEL_RE = /(위탁업무|위탁\s*업무|위탁업무\s*내용|위탁\s*내용|업무\s*내용|처리업무|처리\s*목적)/;
const RETENTION_LABEL_RE = /(보유|이용기간|계약\s*종료|기간)/;
const CORP_MARKER_RE = /(㈜|\(주\)|주식회사|유한회사|\(유\)|사단법인|재단법인|의료법인|학교법인)/;
const HANGUL_OR_WORD_RE = /[가-힣A-Za-z]/;

const NOISE_TERMS = [
  '개인정보',
  '정보주체',
  '수탁자',
  '수탁업체',
  '위탁업무',
  '위탁 업무',
  '위탁계약',
  '위탁받는',
  '처리위탁',
  '처리 위탁',
  '위탁기관',
  '업무 내용',
  '보유 및 이용기간',
  '보유기간',
  '이용기간',
  '제공받는 자',
  '제공받는자',
  '제공 목적',
  '제공항목',
  '제공 항목',
  '제3자',
  '제 3자',
  '국외이전',
  '해당사항',
  '해당 사항',
  '해당없음',
  '없음',
  '고지합니다',
  '공개하도록',
  '감독하고',
  '관계 법령',
  '법령',
  '계약서',
  '문서에 명시',
  '아래와 같습니다',
  '다음과 같습니다',
  '서비스 향상',
  '서비스 이용',
  '채용 서비스',
  '고객 상담',
  '상담 서비스',
  '웹사이트',
  '사이트',
  '시스템 관리',
  '이벤트 진행',
  '마케팅 업무',
  '제세공과금',
  '문의 답변',
  '원활한',
  '처리하고',
  '처리하며',
  '처리합니다',
  '종료일까지',
  '목적 달성',
  '보존 기간',
  '민원 응대',
  '목차',
  '바로가기',
  '확인할 수 있습니다',
];

function usage() {
  console.log(`Usage:
  node scripts/deep_extract_trustees.js [--type table|dom|image|all] [--companies name1,name2] [--limit n] [--out file]

Examples:
  node scripts/deep_extract_trustees.js --type table --companies "(주)대우건설,(주)케이씨씨_1"
  node scripts/deep_extract_trustees.js --type all --limit 20`);
}

function parseArgs(argv) {
  const args = {
    type: 'table',
    companies: [],
    limit: null,
    out: DEFAULT_OUT,
    verbose: false,
  };

  for (let i = 2; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      usage();
      process.exit(0);
    }
    if (arg === '--type') args.type = argv[++i] || args.type;
    else if (arg === '--companies') args.companies = splitCsv(argv[++i] || '');
    else if (arg === '--limit') args.limit = Number(argv[++i]);
    else if (arg === '--out') args.out = path.resolve(argv[++i] || args.out);
    else if (arg === '--verbose') args.verbose = true;
    else throw new Error(`Unknown argument: ${arg}`);
  }

  if (!['table', 'dom', 'image', 'all'].includes(args.type)) {
    throw new Error(`Unsupported --type: ${args.type}`);
  }

  return args;
}

function splitCsv(value) {
  return value
    .split(',')
    .map((v) => v.trim())
    .filter(Boolean);
}

function normalizeName(name) {
  return String(name || '')
    .replace(/\.txt$/i, '')
    .replace(/_\d+$/, '')
    .replace(/\s+/g, '')
    .replace(/[㈜]/g, '(주)')
    .replace(/\(주\)|주식회사|유한회사|\(유\)/g, '')
    .toLowerCase();
}

function displayNameFromFile(file) {
  return file.replace(/\.txt$/i, '');
}

function loadTargets(args) {
  const files = fs.existsSync(POLICIES_DIR)
    ? fs.readdirSync(POLICIES_DIR).filter((f) => f.endsWith('.txt'))
    : [];

  let selected = files.map((file) => ({
    company: displayNameFromFile(file),
    file,
    policyPath: path.join(POLICIES_DIR, file),
  }));

  if (args.companies.length > 0) {
    const picked = [];
    for (const wanted of args.companies) {
      const exact = selected.filter((target) => target.company === wanted);
      if (exact.length) {
        picked.push(...exact);
        continue;
      }

      const normalizedWanted = normalizeName(wanted);
      picked.push(...selected.filter((target) => normalizeName(target.company) === normalizedWanted));
    }

    const seen = new Set();
    selected = picked.filter((target) => {
      if (seen.has(target.file)) return false;
      seen.add(target.file);
      return true;
    });
  } else if (fs.existsSync(PARSED_V3)) {
    const parsed = JSON.parse(fs.readFileSync(PARSED_V3, 'utf8'));
    const ghostNames = new Set();
    for (const policy of parsed) {
      if ((policy.data_outsourcing || []).length > 0) continue;
      const file = policy.source_file || `${policy.company_name}.txt`;
      const policyPath = path.join(POLICIES_DIR, file);
      if (!fs.existsSync(policyPath)) continue;
      const text = fs.readFileSync(policyPath, 'utf8');
      if (hasOutsourcingHint(text)) ghostNames.add(normalizeName(policy.company_name));
    }
    selected = selected.filter((target) => ghostNames.has(normalizeName(target.company)));
  }

  if (Number.isFinite(args.limit) && args.limit > 0) selected = selected.slice(0, args.limit);
  return selected;
}

function hasOutsourcingHint(text) {
  return OUTSOURCING_HINTS.some((hint) => text.includes(hint));
}

function cleanLine(line) {
  return String(line || '')
    .replace(/\u00a0/g, ' ')
    .replace(/\s*\n+\s*/g, ' ')
    .replace(/[ \t]+/g, (m) => (m.includes('\t') ? '\t' : ' '))
    .trim();
}

function cleanTrusteeName(name) {
  let value = String(name || '')
    .replace(/\u00a0/g, ' ')
    .replace(/^[\s:：\-–—ㆍ·•*※\d.)⑴①②③④⑤⑥⑦⑧⑨⑩]+/, '')
    .replace(/\s+/g, ' ')
    .replace(/[\s:：\-–—ㆍ·•*※]+$/, '')
    .trim();

  value = value.replace(/^수탁(?:자|업체)?\s*[:：]\s*/, '').trim();
  value = value.replace(/^위탁받는\s*자(?:\(수탁자\))?\s*[:：]\s*/, '').trim();
  value = value.replace(/^업체명\s*[:：]\s*/, '').trim();
  value = value.replace(/^기관명\s*[:：]\s*/, '').trim();

  return value;
}

function isNextSectionLine(line) {
  if (!line) return false;
  if (NEXT_SECTION_HINTS.some((hint) => line.includes(hint))) return true;
  if (/^(제\s*)?\d{1,2}\s*[.조장절]/.test(line) && !hasOutsourcingHint(line)) return true;
  if (/^[가-하]\.\s*/.test(line) && !hasOutsourcingHint(line)) return true;
  return false;
}

function isLikelyTrusteeName(raw, ownerName = '') {
  const value = cleanTrusteeName(raw);
  if (!value || value.length < 2 || value.length > 60) return false;
  if (!HANGUL_OR_WORD_RE.test(value)) return false;
  if (NOISE_TERMS.some((term) => value.includes(term))) return false;
  if (/^(제\s*)?\d{1,2}\s*[.조장절]/.test(value)) return false;
  if (/^[①-⑩]\s*$/.test(value)) return false;
  if (/[?？]$/.test(value)) return false;
  if (/[.!。]$/.test(value) && value.length > 18) return false;
  if (value.includes('http://') || value.includes('https://')) return false;
  if (value.includes('@')) return false;
  if (/^[\d\s\-./]+$/.test(value)) return false;
  if (/(까지|합니다|됩니다|합니다\.|됩니다\.|있습니다|아닙니다|않습니다)$/.test(value)) return false;
  if (ownerName) {
    const owner = normalizeName(ownerName);
    const candidate = normalizeName(value);
    if (candidate && owner && (candidate.includes(owner) || owner.includes(candidate))) return false;
  }

  if (CORP_MARKER_RE.test(value)) return true;
  if (/[A-Z]{2,}/.test(value) && value.length <= 25) return true;
  if (/^[가-힣A-Za-z0-9&().,\-\s]+$/.test(value) && value.length <= 30) return true;
  return false;
}

function inferTaskFromCells(cells, trusteeIndex) {
  const after = cells.slice(trusteeIndex + 1).find((cell) => cell && !RETENTION_LABEL_RE.test(cell));
  if (after && !isLikelyTrusteeName(after)) return after;
  const before = cells.slice(0, trusteeIndex).reverse().find((cell) => cell && !RETENTION_LABEL_RE.test(cell));
  if (before && !TRUSTEE_LABEL_RE.test(before) && !isLikelyTrusteeName(before)) return before;
  return '';
}

function makeEvidence(lines, index, radius = 2) {
  const start = Math.max(0, index - radius);
  const end = Math.min(lines.length, index + radius + 1);
  return lines.slice(start, end).filter(Boolean).join(' / ');
}

function addFinding(findings, finding) {
  const trustee = cleanTrusteeName(finding.trustee);
  if (!trustee) return;

  const splitTrustees = splitTrusteeCell(trustee);
  if (splitTrustees.length > 1) {
    for (const splitTrustee of splitTrustees) addFinding(findings, { ...finding, trustee: splitTrustee });
    return;
  }

  const key = normalizeName(trustee);
  if (!key) return;

  const existing = findings.find((item) => normalizeName(item.trustee) === key);
  if (existing) {
    if (!existing.task && finding.task) existing.task = finding.task;
    existing.methods = Array.from(new Set([...(existing.methods || [existing.method]), finding.method].filter(Boolean)));
    existing.confidence = Math.max(existing.confidence || 0, finding.confidence || 0);
    if (!existing.evidence && finding.evidence) existing.evidence = finding.evidence;
    return;
  }

  findings.push({
    trustee,
    task: finding.task || '',
    method: finding.method,
    confidence: finding.confidence,
    evidence: finding.evidence || '',
  });
}

const CORP_SUFFIX_FRAGMENT_RE = /^(주식회사|유한회사|사단법인|재단법인|의료법인|학교법인|Inc\.?|Ltd\.?|Corp\.?|Co\.?|LLC|GmbH|Service Inc\.?|컴퍼니|코퍼레이션|그룹)$/i;

function splitTrusteeCell(value) {
  if (!/[,，]/.test(value)) return [value];
  const parts = value.split(/[,，]/).map(cleanTrusteeName).filter(Boolean);

  // Re-join fragments that are bare corporate suffixes onto the preceding name,
  // e.g. "Workday, Inc." should not split into "Workday" + "Inc.".
  const merged = [];
  for (const part of parts) {
    if (merged.length && CORP_SUFFIX_FRAGMENT_RE.test(part)) {
      merged[merged.length - 1] = `${merged[merged.length - 1]}, ${part}`;
    } else {
      merged.push(part);
    }
  }

  return merged.filter((item) => item.length > 1);
}

function getRelevantBlocks(lines) {
  const blocks = [];
  for (let i = 0; i < lines.length; i++) {
    if (!hasOutsourcingHint(lines[i])) continue;

    const start = Math.max(0, i - 2);
    let end = Math.min(lines.length, i + 80);
    for (let j = i + 1; j < Math.min(lines.length, i + 120); j++) {
      if (isNextSectionLine(lines[j])) {
        end = j;
        break;
      }
    }
    blocks.push({ start, end });
  }

  if (blocks.length === 0) return [];

  const merged = [];
  for (const block of blocks) {
    const last = merged[merged.length - 1];
    if (last && block.start <= last.end + 3) last.end = Math.max(last.end, block.end);
    else merged.push(block);
  }
  return merged;
}

function extractFromColonSyntax(lines, ownerName) {
  const findings = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!TRUSTEE_LABEL_RE.test(line) || !/[:：]/.test(line)) continue;

    const candidate = cleanTrusteeName(line.split(/[:：]/).slice(1).join(':'));
    if (!isLikelyTrusteeName(candidate, ownerName)) continue;

    let task = '';
    for (let j = i + 1; j < Math.min(lines.length, i + 5); j++) {
      if (TASK_LABEL_RE.test(lines[j]) && /[:：]/.test(lines[j])) {
        task = lines[j].split(/[:：]/).slice(1).join(':').trim();
        break;
      }
    }

    addFinding(findings, {
      trustee: candidate,
      task,
      method: 'linearized-label',
      confidence: 0.92,
      evidence: makeEvidence(lines, i),
    });
  }
  return findings;
}

function extractFromTabbedRows(lines, ownerName) {
  const findings = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.includes('\t')) continue;

    const cells = line.split('\t').map(cleanLine).filter(Boolean);
    if (cells.length < 2) continue;

    const hasHeader = cells.some((cell) => TRUSTEE_LABEL_RE.test(cell));
    if (hasHeader) continue;

    for (let cellIndex = 0; cellIndex < cells.length; cellIndex++) {
      const cell = cells[cellIndex];
      if (!isLikelyTrusteeName(cell, ownerName)) continue;

      addFinding(findings, {
        trustee: cell,
        task: inferTaskFromCells(cells, cellIndex),
        method: 'tabbed-row',
        confidence: CORP_MARKER_RE.test(cell) ? 0.94 : 0.78,
        evidence: line,
      });
      break;
    }
  }
  return findings;
}

function nearestNonEmpty(lines, index, direction, maxDistance = 5) {
  for (let distance = 1; distance <= maxDistance; distance++) {
    const line = lines[index + direction * distance];
    if (line) return { line, index: index + direction * distance };
  }
  return null;
}

function extractFromLooseRows(lines, ownerName) {
  const findings = [];
  let recentHeaders = [];

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line) continue;
    if (line.includes('\t')) continue;

    if (TRUSTEE_LABEL_RE.test(line) || TASK_LABEL_RE.test(line) || RETENTION_LABEL_RE.test(line)) {
      recentHeaders.push({ line, index: i });
      recentHeaders = recentHeaders.filter((h) => i - h.index <= 15);
      continue;
    }

    if (!isLikelyTrusteeName(line, ownerName)) continue;

    const nearTrusteeHeader = recentHeaders.some((h) => TRUSTEE_LABEL_RE.test(h.line));
    const prev = nearestNonEmpty(lines, i, -1);
    const prev2 = prev ? nearestNonEmpty(lines, prev.index, -1) : null;
    const next = nearestNonEmpty(lines, i, 1);

    let task = '';
    let confidence = CORP_MARKER_RE.test(line) ? 0.86 : 0.7;

    if (nearTrusteeHeader && next && !isLikelyTrusteeName(next.line, ownerName) && !isNextSectionLine(next.line)) {
      task = next.line;
      confidence += 0.06;
    }

    if (!task && prev2 && TASK_LABEL_RE.test(recentHeaders.map((h) => h.line).join(' '))) {
      const previousCandidates = [prev2.line, prev && prev.line].filter(Boolean);
      task = previousCandidates.find((candidate) => candidate && !RETENTION_LABEL_RE.test(candidate) && !TRUSTEE_LABEL_RE.test(candidate)) || '';
      if (task) confidence += 0.05;
    }

    if (!CORP_MARKER_RE.test(line)) continue;

    addFinding(findings, {
      trustee: line,
      task,
      method: 'linearized-table',
      confidence: Math.min(confidence, 0.9),
      evidence: makeEvidence(lines, i),
    });
  }

  return findings;
}

function extractFromHeaderSequences(lines, ownerName) {
  const findings = [];
  const compact = lines
    .map((line, index) => ({ line, index }))
    .filter((item) => item.line);

  for (let i = 0; i < compact.length; i++) {
    const headerItems = [];
    let j = i;

    while (j < compact.length && headerItems.length < 6) {
      const line = compact[j].line;
      if (TRUSTEE_LABEL_RE.test(line) || TASK_LABEL_RE.test(line) || RETENTION_LABEL_RE.test(line)) {
        headerItems.push(compact[j]);
        j++;
        continue;
      }
      break;
    }

    if (headerItems.length < 2) continue;

    const headers = headerItems.map((item) => item.line);
    const trusteeIndex = headers.findIndex((header) => TRUSTEE_LABEL_RE.test(header));
    const taskIndex = headers.findIndex((header) => TASK_LABEL_RE.test(header));
    if (trusteeIndex < 0 || taskIndex < 0) continue;

    const width = headers.length;
    let rowStart = j;

    while (rowStart + trusteeIndex < compact.length) {
      const rowItems = compact.slice(rowStart, rowStart + width);
      if (rowItems.length < width) break;
      if (rowItems.some((item) => isNextSectionLine(item.line))) break;
      if (rowItems.some((item) => TRUSTEE_LABEL_RE.test(item.line) || TASK_LABEL_RE.test(item.line))) break;

      const trustee = rowItems[trusteeIndex]?.line || '';
      const task = rowItems[taskIndex]?.line || '';

      if (isLikelyTrusteeName(trustee, ownerName)) {
        addFinding(findings, {
          trustee,
          task,
          method: 'header-sequence-table',
          confidence: CORP_MARKER_RE.test(trustee) ? 0.95 : 0.86,
          evidence: rowItems.map((item) => item.line).join(' | '),
        });
      }

      rowStart += width;
    }
  }

  return findings;
}

function extractTableLikeFromText(text, ownerName) {
  const allLines = text.split(/\r?\n/).map(cleanLine);
  const blocks = getRelevantBlocks(allLines);
  const findings = [];

  for (const block of blocks) {
    const lines = allLines.slice(block.start, block.end);
    for (const finding of extractFromColonSyntax(lines, ownerName)) addFinding(findings, finding);
    for (const finding of extractFromTabbedRows(lines, ownerName)) addFinding(findings, finding);
    for (const finding of extractFromHeaderSequences(lines, ownerName)) addFinding(findings, finding);
    for (const finding of extractFromLooseRows(lines, ownerName)) addFinding(findings, finding);
  }

  return findings;
}

function tableRecover(targets) {
  const results = [];
  for (const target of targets) {
    const text = fs.readFileSync(target.policyPath, 'utf8');
    const trustees = extractTableLikeFromText(text, target.company);
    results.push({
      company: target.company,
      source_file: target.file,
      type: 'table',
      recovered_count: trustees.length,
      trustees,
    });
  }
  return results;
}

async function domRecover(targets) {
  const { chromium } = require('playwright');
  const targetsWithUrls = buildUrlIndex(targets);
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    userAgent:
      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36',
  });

  const results = [];
  for (const target of targetsWithUrls) {
    if (!target.urls.length) {
      results.push({
        company: target.company,
        source_file: target.file,
        type: 'dom',
        recovered_count: 0,
        trustees: [],
        notes: ['no source URL found'],
      });
      continue;
    }

    const page = await context.newPage();
    const companyResult = {
      company: target.company,
      source_file: target.file,
      source_urls: target.urls,
      type: 'dom',
      recovered_count: 0,
      trustees: [],
      notes: [],
      clicked: [],
    };

    try {
      await openLikelyPolicyPage(page, target.urls[0]);
      await collectDomFindings(page, target.company, companyResult, 'initial-dom');
      await clickRelevantControls(page, target.company, companyResult);
      companyResult.recovered_count = companyResult.trustees.length;
    } catch (err) {
      companyResult.notes.push(err.message);
    } finally {
      await page.close();
    }

    results.push(companyResult);
  }

  await browser.close();
  return results;
}

async function imageRecover(targets) {
  const { chromium } = require('playwright');
  const targetsWithUrls = buildUrlIndex(targets);
  const tesseract = commandExists('tesseract');
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ ignoreHTTPSErrors: true });
  const results = [];

  const artifactDir = path.join(ROOT, 'data/domain-resolution/deep-extract/ocr-candidates');
  fs.mkdirSync(artifactDir, { recursive: true });

  for (const target of targetsWithUrls) {
    const page = await context.newPage();
    const result = {
      company: target.company,
      source_file: target.file,
      source_urls: target.urls,
      type: 'image',
      recovered_count: 0,
      trustees: [],
      image_candidates: [],
      notes: [],
    };

    try {
      if (!target.urls.length) throw new Error('no source URL found');
      await openLikelyPolicyPage(page, target.urls[0]);
      const candidates = await collectImageCandidates(page);
      result.image_candidates = candidates.map((candidate) => ({
        src: candidate.src,
        alt: candidate.alt,
        nearbyText: candidate.nearbyText,
      }));

      if (!tesseract) {
        result.notes.push('tesseract not found; OCR candidates only');
      } else {
        for (let i = 0; i < Math.min(candidates.length, 5); i++) {
          const handle = candidates[i].handle;
          try {
            const box = await handle.boundingBox();
            if (!box || box.width < 80 || box.height < 40) continue;
            const safeCompany = target.company.replace(/[^\w가-힣.-]+/g, '_');
            const imagePath = path.join(artifactDir, `${safeCompany}_${i + 1}.png`);
            await handle.screenshot({ path: imagePath });
            const ocr = spawnSync('tesseract', [imagePath, 'stdout', '-l', 'kor+eng', '--psm', '6'], {
              encoding: 'utf8',
            });
            if (ocr.stdout) {
              const ocrFindings = extractTableLikeFromText(ocr.stdout, target.company);
              for (const finding of ocrFindings) {
                addFinding(result.trustees, { ...finding, method: 'ocr-image', confidence: Math.min(finding.confidence, 0.75) });
              }
            }
          } catch (err) {
            result.notes.push(`image OCR skipped: ${err.message}`);
          }
        }
      }
      result.recovered_count = result.trustees.length;
    } catch (err) {
      result.notes.push(err.message);
    } finally {
      await page.close();
    }

    results.push(result);
  }

  await browser.close();
  return results;
}

function readSourceUrlFromText(policyPath) {
  const firstLines = fs.readFileSync(policyPath, 'utf8').split(/\r?\n/).slice(0, 8);
  const source = firstLines.find((line) => /^SOURCE URL:/i.test(line));
  if (!source) return null;
  return source.replace(/^SOURCE URL:\s*/i, '').trim();
}

function buildUrlIndex(targets) {
  const map = new Map();
  for (const target of targets) {
    map.set(normalizeName(target.company), new Set());
    const sourceUrl = readSourceUrlFromText(target.policyPath);
    if (sourceUrl && /^https?:\/\//i.test(sourceUrl)) map.get(normalizeName(target.company)).add(sourceUrl);
  }

  const jsonFiles = [
    ...fs.readdirSync(path.join(ROOT, 'data/domain-resolution')).filter((f) => /^url_batch_multi_.*\.json$/.test(f)),
    'results.json',
  ];

  for (const file of jsonFiles) {
    const fullPath = path.join(ROOT, 'data/domain-resolution', file);
    if (!fs.existsSync(fullPath)) continue;
    let data;
    try {
      data = JSON.parse(fs.readFileSync(fullPath, 'utf8'));
    } catch {
      continue;
    }
    if (!Array.isArray(data)) continue;

    for (const item of data) {
      const key = normalizeName(item.company);
      if (!map.has(key)) continue;
      const urls = item.policy_urls || [item.source_url].filter(Boolean);
      for (const url of urls) {
        if (url && /^https?:\/\//i.test(url)) map.get(key).add(url);
      }
    }
  }

  return targets.map((target) => ({
    ...target,
    urls: Array.from(map.get(normalizeName(target.company)) || []),
  }));
}

async function openLikelyPolicyPage(page, url) {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 25000 });
  await page.waitForTimeout(1500);

  let text = await page.evaluate(() => (document.body ? document.body.innerText : ''));
  if (hasOutsourcingHint(text) && text.includes('개인정보')) return;

  const clicked = await clickFirstPrivacyLink(page);
  if (clicked) {
    await page.waitForTimeout(1800);
    return;
  }

  text = await page.evaluate(() => (document.body ? document.body.innerText : ''));
  if (!text.includes('개인정보')) throw new Error('page does not look like a privacy policy');
}

async function clickFirstPrivacyLink(page) {
  const candidates = await page.locator('a, button, [role="button"]').evaluateAll((nodes) =>
    nodes
      .map((node, index) => {
        const text = (node.innerText || node.textContent || '').trim();
        const href = node.href || node.getAttribute('href') || '';
        const title = node.getAttribute('title') || '';
        return { index, text, href, title };
      })
      .filter((item) => /개인정보|privacy/i.test(`${item.text} ${item.href} ${item.title}`))
      .slice(0, 8)
  );

  for (const candidate of candidates) {
    const locator = page.locator('a, button, [role="button"]').nth(candidate.index);
    try {
      if (candidate.href && !candidate.href.startsWith('javascript:')) {
        await page.goto(candidate.href, { waitUntil: 'domcontentloaded', timeout: 20000 });
      } else {
        await locator.click({ timeout: 5000 });
      }
      return true;
    } catch {
      continue;
    }
  }
  return false;
}

async function collectDomFindings(page, ownerName, result, method) {
  const frameResults = [];
  for (const frame of page.frames()) {
    try {
      const frameData = await frame.evaluate(() => {
        const tables = Array.from(document.querySelectorAll('table')).map((table, tableIndex) => ({
          tableIndex,
          text: table.innerText || '',
          rows: Array.from(table.querySelectorAll('tr')).map((tr) =>
            Array.from(tr.children).map((cell) => (cell.innerText || cell.textContent || '').trim())
          ),
        }));
        return {
          url: location.href,
          text: document.body ? document.body.innerText : '',
          tables,
        };
      });
      frameResults.push(frameData);
    } catch {
      // Cross-origin frames may not be script-readable.
    }
  }

  for (const frameData of frameResults) {
    for (const table of frameData.tables) {
      const findings = extractFromDomTableRows(table.rows, ownerName, table.text);
      for (const finding of findings) {
        addFinding(result.trustees, {
          ...finding,
          method,
          evidence: `${frameData.url} table#${table.tableIndex}: ${finding.evidence}`,
        });
      }
    }

    for (const finding of extractTableLikeFromText(frameData.text, ownerName)) {
      addFinding(result.trustees, {
        ...finding,
        method,
        evidence: `${frameData.url}: ${finding.evidence}`,
      });
    }
  }
}

function extractFromDomTableRows(rows, ownerName, tableText = '') {
  const findings = [];
  if (!Array.isArray(rows)) return findings;

  let headers = [];
  let hasTrusteeHeader = false;
  const tableIsOutsourcing = /위탁|수탁/.test(tableText);
  const isTrusteeHeader = (cell) => TRUSTEE_LABEL_RE.test(cell) || (tableIsOutsourcing && /제공\s*업체|업체/.test(cell));
  const isTaskHeader = (cell) => TASK_LABEL_RE.test(cell) || (tableIsOutsourcing && /제공\s*목적|목적/.test(cell));

  for (const row of rows) {
    const cells = row.map(cleanLine).filter(Boolean);
    if (cells.length === 0) continue;

    if (!hasTrusteeHeader && cells.some((cell) => isTrusteeHeader(cell))) {
      headers = cells;
      hasTrusteeHeader = true;
      continue;
    }

    if (!hasTrusteeHeader) continue;

    let trusteeIndex = -1;
    trusteeIndex = headers.findIndex((header) => isTrusteeHeader(header));
    if (trusteeIndex < 0 || trusteeIndex >= cells.length) continue;
    if (trusteeIndex < 0) continue;

    const trustee = cells[trusteeIndex];
    if (!isLikelyTrusteeName(trustee, ownerName)) continue;

    let task = '';
    const taskIndex = headers.findIndex((header) => isTaskHeader(header));
    if (taskIndex >= 0 && taskIndex < cells.length) task = cells[taskIndex];
    if (!task) task = inferTaskFromCells(cells, trusteeIndex);

    addFinding(findings, {
      trustee,
      task,
      method: 'dom-table',
      confidence: 0.94,
      evidence: cells.join(' | '),
    });
  }

  return findings;
}

async function clickRelevantControls(page, ownerName, result) {
  const selectors = await page.locator('a, button, [role="button"], input[type="button"], input[type="submit"]').evaluateAll((nodes) =>
    nodes
      .map((node, index) => {
        const text = (node.innerText || node.textContent || node.value || '').trim();
        const href = node.href || node.getAttribute('href') || '';
        const title = node.getAttribute('title') || '';
        const aria = node.getAttribute('aria-label') || '';
        const onclick = node.getAttribute('onclick') || '';
        return { index, text, href, title, aria, onclick };
      })
      .filter((item) => /수탁|위탁|제휴업체|개인정보보호정책|고객정보보호제도|상세|목록|바로가기|보기/i.test(`${item.text} ${item.href} ${item.title} ${item.aria} ${item.onclick}`))
      .slice(0, 12)
  );

  for (const item of selectors) {
    const before = await page.evaluate(() => (document.body ? document.body.innerText : ''));
    const locator = page.locator('a, button, [role="button"], input[type="button"], input[type="submit"]').nth(item.index);
    try {
      const popupPromise = page.waitForEvent('popup', { timeout: 3000 }).catch(() => null);
      if (item.href && /^https?:\/\//i.test(item.href)) {
        await page.goto(item.href, { waitUntil: 'domcontentloaded', timeout: 20000 });
      } else {
        await locator.click({ timeout: 5000 });
      }

      const popup = await popupPromise;
      if (popup) {
        await popup.waitForLoadState('domcontentloaded', { timeout: 10000 }).catch(() => {});
        await popup.waitForTimeout(1000);
        result.clicked.push({ text: item.text, href: item.href, opened: popup.url() });
        await collectDomFindings(popup, ownerName, result, 'popup-dom');
        await popup.close().catch(() => {});
      } else {
        await page.waitForTimeout(1200);
        const after = await page.evaluate(() => (document.body ? document.body.innerText : ''));
        result.clicked.push({ text: item.text, href: item.href, changed: after !== before });
        if (after !== before || hasOutsourcingHint(after)) await collectDomFindings(page, ownerName, result, 'clicked-dom');
      }
    } catch (err) {
      result.clicked.push({ text: item.text, href: item.href, error: err.message });
    }
  }
}

async function collectImageCandidates(page) {
  const handles = await page.locator('img, picture img, svg image').elementHandles();
  const result = [];
  for (const handle of handles) {
    const meta = await handle.evaluate((node) => {
      const parentText = (node.closest('section, article, div, li, table, body')?.innerText || '').slice(0, 1000);
      const src = node.currentSrc || node.src || node.getAttribute('href') || node.getAttribute('xlink:href') || '';
      const rect = node.getBoundingClientRect();
      return {
        src,
        alt: node.getAttribute('alt') || '',
        title: node.getAttribute('title') || '',
        nearbyText: parentText,
        width: rect.width,
        height: rect.height,
      };
    });
    const haystack = `${meta.src} ${meta.alt} ${meta.title} ${meta.nearbyText}`;
    const imageLabel = `${meta.src} ${meta.alt} ${meta.title}`;
    const looksDecorative = /logo|flogo|mlogo|btn|button|top|icon|arrow|gnb|sns/i.test(imageLabel);
    const hasOutsourcingContext = /수탁|위탁/i.test(haystack);
    if (hasOutsourcingContext && !looksDecorative && meta.width >= 80 && meta.height >= 40) result.push({ ...meta, handle });
  }
  return result;
}

function commandExists(command) {
  const result = spawnSync('command', ['-v', command], { shell: true, encoding: 'utf8' });
  return result.status === 0;
}

async function main() {
  const args = parseArgs(process.argv);
  const targets = loadTargets(args);
  const output = {
    generated_at: new Date().toISOString(),
    type: args.type,
    target_count: targets.length,
    results: [],
  };

  if (args.type === 'table' || args.type === 'all') {
    output.results.push(...tableRecover(targets));
  }
  if (args.type === 'dom' || args.type === 'all') {
    output.results.push(...(await domRecover(targets)));
  }
  if (args.type === 'image' || args.type === 'all') {
    output.results.push(...(await imageRecover(targets)));
  }

  fs.mkdirSync(path.dirname(args.out), { recursive: true });
  fs.writeFileSync(args.out, JSON.stringify(output, null, 2), 'utf8');

  const totalRecovered = output.results.reduce((sum, item) => sum + (item.recovered_count || 0), 0);
  const companiesRecovered = new Set(output.results.filter((item) => item.recovered_count > 0).map((item) => item.company));
  console.log(`Targets: ${targets.length}`);
  console.log(`Recovered trustees: ${totalRecovered}`);
  console.log(`Companies with recovery: ${companiesRecovered.size}`);
  console.log(`Output: ${args.out}`);
}

main().catch((err) => {
  console.error(err.stack || err.message);
  process.exit(1);
});

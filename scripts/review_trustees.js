const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const FLOW_MAP = path.join(ROOT, 'docs/flow-map');
const DEFAULT_IN = path.join(FLOW_MAP, 'deep_extracted_trustees.table.json');
const BUCKETS_OUT = path.join(FLOW_MAP, 'deep_extracted_trustees.review_buckets.json');
const VETTED_OUT = path.join(FLOW_MAP, 'deep_extracted_trustees.vetted.json');
const REPORT_OUT = path.join(FLOW_MAP, 'deep_extracted_trustees.review_report.md');

// --- classification vocab ---------------------------------------------------

// Corporate markers => strong signal this is a real organization.
const CORP_MARKER_RE = /(㈜|\(주\)|주식회사|유한회사|\(유\)|사단법인|재단법인|의료법인|학교법인|\(학\)|Inc\.?|Ltd\.?|Corp\.?|LLC|GmbH|컴퍼니|코퍼레이션)/;

// Personal-info field names that leaked from table headers / data columns.
const FIELD_NAMES = new Set([
  '이름', '성명', '구분', '직위', '직책', '소속', '연락처', '이메일', '직무', '사번',
  '생년월일', '생년', '나이', '성별', '입사일', '주민등록번호', '주소', '비밀번호',
  '아이디', '휴대전화번호', '전화번호', '직업', '상담내용', '문의내용', '연령',
  '회원번호', '계좌번호', '카드번호', '비고', '항목', '내용', '목적', '대상',
]);

// Generic non-company words / section fragments / acronyms-for-channels.
const GENERIC_NOISE = new Set([
  '공통', '구매', '렌탈', '미화', '본인인증', '수탁범위', '수탁사', '수탁자', '지원자',
  'LMS', 'MMS', 'SMS', '제공', '수신', '발신', '기타', '해당없음', '없음', '전체',
  '위탁', '위탁받는자', '위탁 받는자', '위탁업무', '제공항목', '렌탈전문대리점',
  '방문판매 모집원', '방문점검 위탁 사업자',
]);

// UI / navigation fragments.
const UI_FRAGMENT_RE = /(자세히보기|자세히\s*보기|바로가기|더보기|더\s*보기|\(자세히|상세보기|목록보기|\(보기\)|클릭)/;

// Section-header / boilerplate phrases.
const SECTION_RE = /(권익침해|고충처리|구제방법|위탁\s*받는\s*자|위탁받는자|수탁범위|위탁업무|처리위탁|처리\s*위탁)/;

// Task-description suffixes (a phrase ending in one of these, no corp marker, is a task not a name).
const TASK_SUFFIX_RE = /(운영|관리|배송|보험|개발|처리|구축|점검|유지보수|상담|발송|운송|교육|마케팅|분석|컨설팅|대행|서비스|업무|시스템|솔루션|지원|제작|검사|모집|채용|판매|조회|확인|진위|보관|시행|구매|렌탈|제공)$/;

// English brand token (e.g. "AWS", "SAP") — keep these even without corp marker.
const EN_BRAND_RE = /[A-Za-z]{2,}/;

// Bare corporate-suffix fragments left over from truncated extraction.
const BARE_SUFFIX_RE = /^(Service\s+)?(Inc\.?|Ltd\.?|Corp\.?|Co\.?|LLC|주식회사|유한회사)$/i;

// Split names where multiple companies were glued together at ㈜/(주) boundaries,
// e.g. "DB손해보험㈜삼성생명㈜한화생명㈜" -> ["DB손해보험㈜","삼성생명㈜","한화생명㈜"].
function splitGluedCorp(name) {
  const s = String(name || '').trim();
  // Split only when a corp marker sits BETWEEN two name chars (suffix of one name,
  // start of the next). A leading "㈜카카오" must NOT split.
  const parts = s.split(/(?<=[가-힣A-Za-z](?:㈜|\(주\)))(?=[가-힣A-Za-z])/);
  return parts.map((p) => p.trim()).filter((p) => p.length > 1);
}

// Normalize a single name: strip HTML tags and leading 위탁/수탁 labels.
function cleanName(s) {
  let v = String(s || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
  v = v.replace(/^[^:：]{0,12}(위탁|수탁|대상자|업체)[^:：]{0,6}[:：]\s*/, '');
  return v.trim();
}

// Cut a task description that trails a corporate marker, e.g.
// "CJ 대한통운㈜ 상품 배송 및 반품" -> "CJ 대한통운㈜". Skips leading-only markers
// (㈜ 나인파이브) and label fragments containing a colon.
function trimTrailingTask(name) {
  const m = name.match(/^(.+?[가-힣A-Za-z](?:㈜|\(주\)))\s+\S/);
  if (m && !/[:：]/.test(m[1])) return m[1].trim();
  return name;
}

// Expand a raw trustee string into one or more cleaned candidate names.
function expandTrustee(name) {
  return splitGluedCorp(cleanName(name))
    .map((n) => trimTrailingTask(n.trim()))
    .filter((n) => n && !BARE_SUFFIX_RE.test(n));
}

function looksLikeTask(name) {
  // Multi-token Korean phrase ending in a task verb/noun and no corporate marker.
  if (CORP_MARKER_RE.test(name)) return false;
  if (!TASK_SUFFIX_RE.test(name)) return false;
  // a single short token like "렌탈" is handled by GENERIC_NOISE; here we target phrases
  return /\s/.test(name) || name.length >= 6;
}

function classify(trustee) {
  const name = String(trustee || '').trim();
  if (!name) return { bucket: 'drop', reason: 'empty' };

  // Hard noise that survives even with a corp marker (rare) is handled first by exact sets.
  if (FIELD_NAMES.has(name)) return { bucket: 'drop', reason: 'field-name' };
  if (GENERIC_NOISE.has(name)) return { bucket: 'drop', reason: 'generic-noise' };
  if (UI_FRAGMENT_RE.test(name)) return { bucket: 'drop', reason: 'ui-fragment' };
  if (SECTION_RE.test(name)) return { bucket: 'drop', reason: 'section-header' };

  // Strong positive: corporate marker.
  if (CORP_MARKER_RE.test(name)) return { bucket: 'keep', reason: 'corp-marker' };

  // No corp marker beyond this point.
  if (looksLikeTask(name)) return { bucket: 'drop', reason: 'task-phrase' };

  // Single-character or pure punctuation -> drop.
  if (name.replace(/[^가-힣A-Za-z0-9]/g, '').length < 2) return { bucket: 'drop', reason: 'too-short' };

  // Everything else is ambiguous -> LLM review (companies w/o marker, e.g. 포스코DX, 로젠택배).
  return { bucket: 'review', reason: EN_BRAND_RE.test(name) ? 'no-marker-en' : 'no-marker-ko' };
}

// --- stages -----------------------------------------------------------------

function flatten(data) {
  const rows = [];
  for (const r of data.results || []) {
    for (const t of r.trustees || []) {
      for (const name of expandTrustee(t.trustee)) {
        rows.push({ company: r.company, source_file: r.source_file, ...t, trustee: name });
      }
    }
  }
  return rows;
}

function runRules(inPath) {
  const data = JSON.parse(fs.readFileSync(inPath, 'utf8'));
  const rows = flatten(data);
  const buckets = { keep: [], review: [], drop: [] };
  for (const row of rows) {
    const { bucket, reason } = classify(row.trustee);
    buckets[bucket].push({ ...row, _reason: reason });
  }

  // Dedup the review bucket by normalized name so the LLM judges each name once.
  const seen = new Map();
  for (const row of buckets.review) {
    const key = row.trustee.replace(/\s+/g, '').toLowerCase();
    if (!seen.has(key)) seen.set(key, { trustee: row.trustee, reason: row._reason, examples: [] });
    const entry = seen.get(key);
    if (entry.examples.length < 3) entry.examples.push({ company: row.company, evidence: (row.evidence || '').slice(0, 160) });
  }
  const reviewUnique = Array.from(seen.values());

  const out = {
    generated_at: new Date().toISOString(),
    source: path.relative(ROOT, inPath),
    counts: {
      total: rows.length,
      keep: buckets.keep.length,
      review_rows: buckets.review.length,
      review_unique: reviewUnique.length,
      drop: buckets.drop.length,
    },
    keep: buckets.keep,
    drop: buckets.drop,
    review_unique: reviewUnique,
    review_rows: buckets.review,
  };
  fs.writeFileSync(BUCKETS_OUT, JSON.stringify(out, null, 2), 'utf8');
  console.log('Rules stage complete.');
  console.log(JSON.stringify(out.counts, null, 2));
  console.log('Buckets:', path.relative(ROOT, BUCKETS_OUT));
  console.log(`Next: classify ${reviewUnique.length} unique review names (LLM), save verdicts, then --stage merge.`);
}

function loadVerdicts(verdictsPath) {
  // Accepts {"name": "company"|"not_company"} or [{trustee, verdict}].
  const raw = JSON.parse(fs.readFileSync(verdictsPath, 'utf8'));
  const map = new Map();
  const norm = (s) => String(s).replace(/\s+/g, '').toLowerCase();
  if (Array.isArray(raw)) {
    for (const r of raw) map.set(norm(r.trustee), r.verdict);
  } else {
    for (const [k, v] of Object.entries(raw)) map.set(norm(k), v);
  }
  return map;
}

function runMerge(inPath, verdictsPath) {
  const data = JSON.parse(fs.readFileSync(inPath, 'utf8'));
  const verdicts = verdictsPath ? loadVerdicts(verdictsPath) : new Map();
  const norm = (s) => String(s).replace(/\s+/g, '').toLowerCase();

  const perCompany = new Map();
  const stats = { keep: 0, review_kept: 0, review_dropped: 0, review_unjudged: 0, drop: 0 };

  for (const r of data.results || []) {
    for (const rawTrustee of r.trustees || []) {
    for (const name of expandTrustee(rawTrustee.trustee)) {
      const t = { ...rawTrustee, trustee: name };
      const { bucket } = classify(t.trustee);
      let accept = false;
      let provenance = bucket;
      if (bucket === 'keep') { accept = true; stats.keep++; }
      else if (bucket === 'drop') { stats.drop++; }
      else { // review
        const verdict = verdicts.get(norm(t.trustee));
        if (verdict === 'company') { accept = true; provenance = 'review-llm'; stats.review_kept++; }
        else if (verdict === 'not_company') { stats.review_dropped++; }
        else { stats.review_unjudged++; } // unjudged review -> excluded from vetted
      }
      if (!accept) continue;

      if (!perCompany.has(r.company)) perCompany.set(r.company, { company: r.company, source_file: r.source_file, trustees: [] });
      const entry = perCompany.get(r.company);
      if (!entry.trustees.some((x) => norm(x.trustee) === norm(t.trustee))) {
        entry.trustees.push({ trustee: t.trustee, task: t.task || '', confidence: t.confidence, provenance });
      }
    }
    }
  }

  const results = Array.from(perCompany.values())
    .map((c) => ({ ...c, recovered_count: c.trustees.length }))
    .filter((c) => c.recovered_count > 0)
    .sort((a, b) => b.recovered_count - a.recovered_count);

  const totalTrustees = results.reduce((s, c) => s + c.recovered_count, 0);
  const vetted = {
    generated_at: new Date().toISOString(),
    source: path.relative(ROOT, inPath),
    verdicts_source: verdictsPath ? path.relative(ROOT, verdictsPath) : null,
    company_count: results.length,
    trustee_count: totalTrustees,
    stats,
    results,
  };
  fs.writeFileSync(VETTED_OUT, JSON.stringify(vetted, null, 2), 'utf8');

  // Markdown report
  const lines = [];
  lines.push('# Deep-extracted trustees — review report', '');
  lines.push(`- generated: ${vetted.generated_at}`);
  lines.push(`- source: \`${vetted.source}\``);
  lines.push(`- verdicts: ${verdictsPath ? '`' + vetted.verdicts_source + '`' : '_none (review bucket excluded)_'}`);
  lines.push('', '## Triage stats', '');
  lines.push('| bucket | rows |');
  lines.push('| --- | --- |');
  lines.push(`| corp-marker keep | ${stats.keep} |`);
  lines.push(`| review → kept (LLM) | ${stats.review_kept} |`);
  lines.push(`| review → dropped (LLM) | ${stats.review_dropped} |`);
  lines.push(`| review → unjudged | ${stats.review_unjudged} |`);
  lines.push(`| rule-dropped | ${stats.drop} |`);
  lines.push('', `**Vetted: ${totalTrustees} trustees across ${results.length} companies.**`, '');
  lines.push('## Top companies by recovered trustee count', '');
  for (const c of results.slice(0, 30)) {
    lines.push(`- **${c.company}** (${c.recovered_count}): ${c.trustees.map((t) => t.trustee).join(', ')}`);
  }
  fs.writeFileSync(REPORT_OUT, lines.join('\n'), 'utf8');

  console.log('Merge stage complete.');
  console.log(JSON.stringify({ company_count: results.length, trustee_count: totalTrustees, stats }, null, 2));
  console.log('Vetted:', path.relative(ROOT, VETTED_OUT));
  console.log('Report:', path.relative(ROOT, REPORT_OUT));
}

function main() {
  const argv = process.argv.slice(2);
  const args = { stage: 'rules', in: DEFAULT_IN, verdicts: null };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--stage') args.stage = argv[++i];
    else if (argv[i] === '--in') args.in = path.resolve(argv[++i]);
    else if (argv[i] === '--verdicts') args.verdicts = path.resolve(argv[++i]);
    else throw new Error(`Unknown arg: ${argv[i]}`);
  }

  if (args.stage === 'rules') runRules(args.in);
  else if (args.stage === 'merge') runMerge(args.in, args.verdicts);
  else throw new Error(`Unknown stage: ${args.stage}`);
}

main();

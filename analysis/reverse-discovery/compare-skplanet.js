const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const root = path.join(__dirname, '../..');
const inventory = JSON.parse(execFileSync(process.execPath,
  [path.join(__dirname, 'query.js'), 'SK플래닛', '--format', 'json'], { encoding: 'utf8' }));
const expected = [
  ['행복커넥트', ['행복커넥트']],
  ['SK텔레콤', ['SK텔레콤']],
  ['SK가스', ['SK가스']],
  ['밀알복지재단', ['밀알복지재단']],
  ['플랜코리아', ['플랜코리아']],
  ['세이브더칠드런', ['세이브더칠드런']],
  ['한림대동탄성심병원', ['한림', '동탄성심병원']],
  ['크레파스솔루션', ['크레파스솔루션']],
  ['행복나래', ['행복나래']],
  ['행복ICT', ['행복ICT']],
];
const origins = new Set(inventory.incoming.map(row => row.from));
const rows = expected.map(([name, aliases]) => ({
  institution: name, in_policy_graph: aliases.some(alias => [...origins].some(origin => origin.includes(alias))),
  note: 'A match identifies a company-level parsed relation only; service and current operation require source review.',
}));
const report = [
  '# SK플래닛 초기 대조', '',
  '기준: 복사된 방침 파싱본과 2026-12-09 수동 조사 보고서. 자동 이름 대조 결과이며 관계 확정이나 미등록 자산 판정이 아니다.', '',
  `- 위탁 유입: ${inventory.incoming.filter(row => row.kind === 'outsourcing').length}건`,
  `- 제3자 제공 유입: ${inventory.incoming.filter(row => row.kind === 'third_party_provision').length}건 (별도 분류)`,
  `- 수탁 유출: ${inventory.outgoing.filter(row => row.kind === 'outsourcing').length}건`,
  `- 수동 서비스/사업 후보: ${inventory.services.length}건`, '',
  '| 수동 조사 기관 | 기존 정책 그래프에 SK플래닛 유입 관계 |', '|---|---|',
  ...rows.map(row => `| ${row.institution} | ${row.in_policy_graph ? '있음' : '없음'} |`), '',
  '없음은 수집 범위 밖, 파싱 누락, 사업 관계만 존재, 과거 관계 중 하나일 수 있다. 원문과 계약 시점을 확인해야 한다.',
  '같은 서비스 또는 시스템의 중복과 실제 운영 책임도 수동 보고서의 S01-S12 근거를 대조해야 한다.', '',
].join('\n');
fs.mkdirSync(path.join(root, 'reports'), { recursive: true });
fs.writeFileSync(path.join(root, 'reports/skplanet-initial-comparison.md'), report);
fs.writeFileSync(path.join(root, 'reports/skplanet-initial-comparison.json'), JSON.stringify({ generated_at: new Date().toISOString(), rows }, null, 2));
fs.writeFileSync(path.join(root, 'reports/skplanet-initial-comparison.csv'),
  'institution,in_policy_graph\n' + rows.map(row => `"${row.institution}",${row.in_policy_graph}`).join('\n') + '\n');
console.log(`Compared ${rows.length} institutions; ${rows.filter(row => row.in_policy_graph).length} graph matches`);

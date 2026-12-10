const fs = require('fs');
const path = require('path');

const policiesDir = path.join(__dirname, '../data/domain-resolution/policies');
const masterDataPath = path.join(__dirname, '../data/domain-resolution/results.json');
// Wait, we had 1054 originally, so there's a batch of targets we fetched.
// I can just find which targets from 'policy_batch_7.json' or 'missing_tier_n.json' are not in policiesDir.
// Let's just scan all possible JSONs that we used as inputs, or just look at `parsed_all_policies_v3.json` before I deleted them. Wait, parsed_all_policies_v3.json was overwritten.
// But I can use Git or just check the list.
// The list was logged in `find_invalid_policies.js` execution earlier! No, only the first 15 were logged.

// Let's find all companies that we know about but are missing from policies.
// I'll extract all unique trustees from the CURRENT parsed_all_policies_v3.json
const currentParsed = JSON.parse(fs.readFileSync(path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json'), 'utf8'));

let currentCollected = new Set(currentParsed.map(p => p.company_name.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim()));
let allTargets = new Set();

currentParsed.forEach(c => {
  const allMentions = [
    ...c.data_outsourcing.map(o => o.trustee),
    ...c.third_party_provision.map(t => t.recipient)
  ];
  allMentions.forEach(t => {
    const cleanT = t.replace(/\([주합유]\)/g, '').replace(/주식회사/g, '').replace(/유한회사/g, '').trim();
    if (!currentCollected.has(cleanT)) {
      allTargets.add(cleanT);
    }
  });
});

const missingList = Array.from(allTargets).map(t => ({ company: t }));
fs.writeFileSync(path.join(__dirname, '../docs/flow-map/missing_purged.json'), JSON.stringify(missingList, null, 2));

console.log(`총 ${missingList.length}개의 미수집 타겟(삭제된 것 포함)을 missing_purged.json으로 추출했습니다.`);

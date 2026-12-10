const fs = require('fs');
const path = require('path');

const dataDir = '/Users/1004276/Downloads/privacy-policy-db/data/domain-resolution';
const emailsPath = path.join(dataDir, 'emails.json');

let emailsData = JSON.parse(fs.readFileSync(emailsPath, 'utf8'));
let newCount = 0;

for (let i = 1; i <= 7; i++) {
  const batchFile = path.join(dataDir, `scratch_batch${i}.json`);
  if (!fs.existsSync(batchFile)) {
    console.log(`Skipping missing ${batchFile}`);
    continue;
  }
  
  const batchData = JSON.parse(fs.readFileSync(batchFile, 'utf8'));
  
  for (const item of batchData) {
    if (item.email_found && item.email.length > 0) {
      // Find the existing entry in emails.json
      const existing = emailsData.find(e => e.company === item.company && e.domain === item.domain);
      if (existing) {
        if (!existing.email_found || existing.email.length === 0) {
          existing.email = item.email;
          existing.email_found = true;
          newCount++;
        }
      } else {
        // If not found (shouldn't happen, but just in case)
        emailsData.push(item);
        newCount++;
      }
    }
  }
}

fs.writeFileSync(emailsPath, JSON.stringify(emailsData, null, 2), 'utf8');
console.log(`Merged batches successfully. Updated ${newCount} companies with new emails.`);

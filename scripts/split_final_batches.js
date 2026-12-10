const fs = require('fs');
const path = require('path');

const docsDir = path.join(__dirname, '../docs/flow-map');
const data = JSON.parse(fs.readFileSync(path.join(docsDir, 'missing_354.json'), 'utf8'));

const chunkSize = Math.ceil(data.length / 5);
for (let i = 0; i < 5; i++) {
  const chunk = data.slice(i * chunkSize, (i + 1) * chunkSize);
  fs.writeFileSync(path.join(docsDir, `missing_batch_final_${i+1}.json`), JSON.stringify(chunk, null, 2));
  console.log(`Batch ${i+1}: ${chunk.length} items`);
}

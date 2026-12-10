# Domain Resolution Summary

This file summarizes the current progress of the DetonGap domain resolution pipeline.

## Pipeline Statistics

- **Total Companies in List**: 862
- **Processed Companies (Checkpointed)**: 862
- **Pending Companies**: 0
- **Successfully Resolved Domains**: 861
- **Unresolved / Pending Domains**: 1

## Output Files

- `data/domain-resolution/results.jsonl`: append-only checkpoint log. Later rows override earlier rows for the same company.
- `data/domain-resolution/results.json`: latest row per company, ordered by `data/isds-companies-862.json`.

## Commands

The local script is a checkpoint skeleton. It does not perform live web search until resolver logic is added.

### Create placeholder checkpoints only
```bash
node scripts/domain/resolveCompanies.js --limit 100
```

### Retry unresolved checkpointed rows after adding resolver logic
```bash
node scripts/domain/resolveCompanies.js --retry-unresolved --limit 100
```

### Regenerate latest JSON and summary from JSONL
```bash
node scripts/domain/resolveCompanies.js --limit 0
```

### Suggested AGY prompt for the next live-search batch
```bash
agy --dangerously-skip-permissions --print-timeout 30m --print "You are in /Users/1004276/Downloads/intranetDomain. Read data/isds-companies-862.json and data/domain-resolution/results.json. Resolve official domains for the next 25 companies not present in results.json. Use web search. Append updated rows to data/domain-resolution/results.jsonl with DNS fields from scripts/domain/fingerprintMx.js. Then run node scripts/domain/resolveCompanies.js --limit 0 to regenerate results.json and summary.md. Never invent domains or emails."
```

---
*Last updated: 2026-06-20T04:24:28.940Z*

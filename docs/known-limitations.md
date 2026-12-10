# Known Limitations

This file lists current limitations that affect interpretation, reproducibility, and operations.

## Repository State

- The working tree is currently uncommitted and contains both structural changes and generated data.
- Root-level engine files appear deleted because they were moved under `apps/intranet-server/`.
- Untracked artifacts include generated reports, temp files, logs, binaries, local lead data, and OS metadata.
- Commit scope should be curated carefully.

## Dataset Limits

- The original target list has 862 companies, but resolved runtime tags cover 861 companies plus 8 legacy vendor test tags.
- Email coverage is high but not complete. Current tag coverage is 743 / 861.
- Email discovery is based on public privacy/contact pages and may include generic privacy offices rather than security owners.
- DNS posture can change at any time. Re-run `scripts/domain/fingerprintMx.js` before publishing current numbers.
- `dmarc = p=none` means policy is published but not enforcement. It is not equivalent to "no DMARC record".

## Flow-Map Parser Limits

- `scripts/parse_to_json_v3.js` uses regexes, keyword sections, and a static ecosystem dictionary.
- `task` and `purpose` values in `parsed_all_policies_v3.json` are placeholders.
- Zero extracted trustees does not prove zero trustees. It may mean the policy uses images, external lists, complex tables, or wording outside the parser's coverage.
- Hub counts are mentions across parsed source records, not necessarily distinct legal contracts.
- Duplicate policy versions for the same company can inflate counts unless explicitly deduplicated for a specific analysis.
- The parser reads raw text files that may contain page chrome, navigation text, unrelated content, or prompt-injection text copied from public websites.

## Flow-Map Report Limits

- Generated visualization HTML embeds data at generation time and can become stale.
- `top_extracted_companies.txt`, `all_aliases.txt`, and final narrative reports should be regenerated after `parsed_all_policies_v3.json` changes.
- "Missing policy URL" is not evidence that a company is closed or that its domain expired.
- "Zombie trustee" findings must be separately validated. The previously cited `(주)두인디지텍` example is not confirmed as a zombie trustee as of 2026-06-22 because `usbclub.co.kr` resolves and serves a current company page.

## Detonation Engine Limits

- The server binds ports 80 and 443 directly.
- The server automatically refreshes cloudflared every 10 minutes and resends email unless `--exe_mode` is set.
- Runtime RSA keys and PINs are ephemeral; restarting invalidates previously sent URLs.
- The IV timing gate is in-memory and process-local.
- `blocked_ips.json` loading compares objects and strings inconsistently in current code; block-list behavior should be tested before relying on it operationally.
- `poisoning_mode` is research-only and legally sensitive.

## Documentation Limits

- Some older documents were written as handoff notes and contain historical assumptions.
- README values should be treated as summary values. Use `docs/runbooks/reproduce-datasets.md` for current recalculation commands.
- If a report is used externally, include the calculation date and commit/state identifier.

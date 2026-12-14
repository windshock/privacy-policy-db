-- 0004: claim_detail.raw_path를 캡처 자신의 원문 경로로 바꾼다. 내용이 같은 원문을 여러 조직이 쓰면
-- document.raw_path는 처음 적재한 파일만 가리켜, 다른 조직의 조회 결과에 엉뚱한 파일 이름이 보였다.
DROP VIEW edge;
DROP VIEW claim_detail;
CREATE VIEW claim_detail AS
SELECT c.claim_id, c.kind, c.from_org_id, fo.canonical_name AS from_name,
       c.to_org_id, tov.canonical_name AS to_name, c.to_name_raw,
       c.task, c.task_status, c.purpose, c.origin, c.origin_detail, c.source_ref,
       s.status, g.grade,
       cap.capture_id, cap.source_url, cap.url_basis, cap.collected_at, cap.collected_at_kind,
       cap.effective_at,
       COALESCE((SELECT ca.path FROM capture_artifact ca WHERE ca.capture_id = cap.capture_id
                 AND ca.kind IN ('raw_text', 'text') ORDER BY ca.kind LIMIT 1), d.raw_path) AS raw_path,
       COALESCE(d.doc_quality, 'unknown') AS doc_quality,
       c.legacy_record_id
FROM claim c
JOIN organization fo ON fo.org_id = c.from_org_id
JOIN organization tov ON tov.org_id = c.to_org_id
JOIN claim_status s ON s.claim_id = c.claim_id
JOIN claim_grade g ON g.claim_id = c.claim_id
LEFT JOIN capture cap ON cap.capture_id = c.capture_id
LEFT JOIN document d ON d.sha256 = cap.sha256;

CREATE VIEW edge AS
SELECT from_org_id, to_org_id, kind,
       COUNT(*) AS n_claims,
       SUM(status = 'verified') AS n_verified,
       SUM(status = 'rejected') AS n_rejected,
       SUM(status IN ('candidate', 'needs_review')) AS n_open,
       MIN(collected_at) AS first_collected_at,
       MAX(collected_at) AS last_collected_at
FROM claim_detail
GROUP BY from_org_id, to_org_id, kind;


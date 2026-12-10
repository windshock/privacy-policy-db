-- 0001: 근거 중심 정책 관계 DB 초기 스키마.
-- 관계는 캡처별 주장(claim)으로 저장하고, 근거(evidence)와 검토(review)는 별도 테이블에 쌓는다.
-- 기업 간 관계(edge)와 정·역방향 조회는 뷰로 계산한다.

CREATE TABLE import_run (
  run_id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('legacy_json', 'case_study', 'collect', 'manual')),
  input_path TEXT,
  input_sha256 TEXT,
  tool_version TEXT NOT NULL,
  started_at TEXT NOT NULL,
  counts_json TEXT
) STRICT;

CREATE TABLE organization (
  org_id TEXT PRIMARY KEY,
  canonical_name TEXT NOT NULL UNIQUE,
  legal_identifier TEXT
) STRICT;

CREATE TABLE org_alias (
  alias TEXT NOT NULL,
  org_id TEXT NOT NULL REFERENCES organization(org_id),
  status TEXT NOT NULL CHECK (status IN ('accepted', 'proposed', 'rejected')),
  source TEXT NOT NULL,
  PRIMARY KEY (alias, org_id)
) STRICT;

CREATE TABLE service (
  service_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  operator_org_id TEXT REFERENCES organization(org_id),
  note TEXT
) STRICT;

CREATE TABLE asset (
  asset_id TEXT PRIMARY KEY,
  type TEXT NOT NULL CHECK (type IN ('web_url', 'domain', 'android_package', 'ios_app_id', 'other')),
  value TEXT NOT NULL,
  developer TEXT,
  UNIQUE (type, value)
) STRICT;

CREATE TABLE service_asset (
  service_id TEXT NOT NULL REFERENCES service(service_id),
  asset_id TEXT NOT NULL REFERENCES asset(asset_id),
  PRIMARY KEY (service_id, asset_id)
) STRICT;

-- 내용 단위 원문. sha256은 원문 텍스트 바이트의 해시다.
CREATE TABLE document (
  sha256 TEXT PRIMARY KEY CHECK (length(sha256) = 64),
  raw_path TEXT NOT NULL,
  bytes INTEGER NOT NULL,
  doc_quality TEXT NOT NULL CHECK (doc_quality IN
    ('policy', 'policy_with_noise', 'not_policy', 'error_page', 'wrong_company', 'unknown')),
  quality_basis TEXT NOT NULL
) STRICT;

-- 어떤 URL을 언제 수집했다는 사건. 실패한 수집도 남긴다(sha256 없음).
CREATE TABLE capture (
  capture_id TEXT PRIMARY KEY,
  sha256 TEXT REFERENCES document(sha256),
  org_id TEXT NOT NULL REFERENCES organization(org_id),
  service_id TEXT REFERENCES service(service_id),
  method TEXT NOT NULL CHECK (method IN ('playwright', 'ego_lite', 'wayback', 'manual', 'legacy')),
  collector_version TEXT,
  status TEXT NOT NULL CHECK (status IN ('ok', 'failed')),
  failure_reason TEXT,
  source_url TEXT,
  url_basis TEXT NOT NULL CHECK (url_basis IN ('header', 'header_redirect', 'discovered', 'manual', 'unknown')),
  final_url TEXT,
  http_status INTEGER,
  collected_at TEXT,
  collected_at_kind TEXT NOT NULL CHECK (collected_at_kind IN ('exact', 'upper_bound', 'unknown')),
  collected_at_basis TEXT,
  effective_at TEXT,
  effective_at_basis TEXT,
  bundle_path TEXT,
  CHECK (status = 'failed' OR sha256 IS NOT NULL),
  CHECK (collected_at_kind = 'unknown' OR collected_at IS NOT NULL)
) STRICT;

CREATE TABLE capture_artifact (
  capture_id TEXT NOT NULL REFERENCES capture(capture_id),
  kind TEXT NOT NULL CHECK (kind IN
    ('warc', 'dom_html', 'text', 'tables_json', 'screenshot', 'pdf', 'action_log', 'raw_text')),
  sha256 TEXT NOT NULL,
  path TEXT NOT NULL,
  PRIMARY KEY (capture_id, kind, sha256)
) STRICT;

CREATE TABLE policy_source (
  source_id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES organization(org_id),
  url TEXT NOT NULL,
  discovered_via TEXT NOT NULL CHECK (discovered_via IN
    ('legacy_header', 'footer_link', 'known_path', 'sitemap', 'app_store', 'search', 'manual')),
  domain_match INTEGER CHECK (domain_match IN (0, 1)),
  status TEXT NOT NULL CHECK (status IN ('active', 'candidate', 'rejected', 'gone')),
  note TEXT,
  UNIQUE (org_id, url)
) STRICT;

CREATE TABLE legacy_record (
  record_id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES import_run(run_id),
  idx INTEGER NOT NULL,
  company_name TEXT NOT NULL,
  source_file TEXT,
  source_kind TEXT NOT NULL CHECK (source_kind IN ('raw_file', 'manual_entry', 'missing_file')),
  capture_id TEXT REFERENCES capture(capture_id),
  note TEXT,
  raw_json TEXT NOT NULL,
  CHECK (source_kind != 'raw_file' OR capture_id IS NOT NULL)
) STRICT;

CREATE TABLE claim (
  claim_id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES import_run(run_id),
  from_org_id TEXT NOT NULL REFERENCES organization(org_id),
  to_org_id TEXT NOT NULL REFERENCES organization(org_id),
  to_name_raw TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('outsourcing', 'sub_outsourcing', 'third_party_provision',
    'operation', 'construction', 'partnership', 'asset_ownership')),
  task TEXT,
  task_status TEXT NOT NULL CHECK (task_status IN ('present', 'placeholder', 'missing', 'not_applicable')),
  purpose TEXT,
  data_categories TEXT,
  origin TEXT NOT NULL CHECK (origin IN ('legacy_parser_v3', 'legacy_manual_entry', 'extractor', 'manual_research')),
  origin_detail TEXT,
  extractor_version TEXT,
  capture_id TEXT REFERENCES capture(capture_id),
  legacy_record_id TEXT REFERENCES legacy_record(record_id),
  source_ref TEXT,
  item_index INTEGER,
  CHECK (from_org_id != to_org_id),
  CHECK (capture_id IS NOT NULL OR legacy_record_id IS NOT NULL OR source_ref IS NOT NULL)
) STRICT;
CREATE INDEX claim_from ON claim(from_org_id);
CREATE INDEX claim_to ON claim(to_org_id);

-- 문자 위치는 UTF-8로 읽은 원문 텍스트의 유니코드 코드포인트 오프셋이다.
CREATE TABLE evidence (
  evidence_id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claim(claim_id),
  capture_id TEXT REFERENCES capture(capture_id),
  quote TEXT,
  char_start INTEGER,
  char_end INTEGER,
  locator_status TEXT NOT NULL CHECK (locator_status IN ('exact', 'ambiguous', 'not_found', 'no_raw')),
  method TEXT NOT NULL,
  CHECK ((char_start IS NULL) = (char_end IS NULL)),
  CHECK (char_start IS NULL OR char_start < char_end)
) STRICT;
CREATE INDEX evidence_claim ON evidence(claim_id);

-- 추가만 한다. 현재 상태는 claim_status 뷰에서 가장 최근 행으로 계산한다.
CREATE TABLE review (
  review_id INTEGER PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claim(claim_id),
  decision TEXT NOT NULL CHECK (decision IN ('verified', 'rejected', 'needs_review')),
  reviewer TEXT NOT NULL,
  reviewed_at TEXT NOT NULL,
  evidence_id TEXT REFERENCES evidence(evidence_id),
  note TEXT,
  CHECK (decision != 'verified' OR evidence_id IS NOT NULL)
) STRICT;
CREATE INDEX review_claim ON review(claim_id);

CREATE TABLE org_observation (
  org_id TEXT NOT NULL REFERENCES organization(org_id),
  kind TEXT NOT NULL,
  value TEXT NOT NULL,
  observed_at TEXT NOT NULL,
  source TEXT NOT NULL,
  PRIMARY KEY (org_id, kind, value, source)
) STRICT;

CREATE TABLE change_candidate (
  change_id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES organization(org_id),
  source_url TEXT NOT NULL,
  prev_capture_id TEXT NOT NULL REFERENCES capture(capture_id),
  next_capture_id TEXT NOT NULL REFERENCES capture(capture_id),
  to_org_id TEXT NOT NULL REFERENCES organization(org_id),
  kind TEXT NOT NULL,
  change_type TEXT NOT NULL CHECK (change_type IN ('added', 'removed', 'changed')),
  status TEXT NOT NULL CHECK (status IN ('candidate', 'verified', 'rejected'))
) STRICT;

CREATE VIEW claim_status AS
SELECT c.claim_id,
       COALESCE((SELECT r.decision FROM review r WHERE r.claim_id = c.claim_id
                 ORDER BY r.review_id DESC LIMIT 1), 'candidate') AS status
FROM claim c;

CREATE VIEW claim_grade AS
SELECT c.claim_id,
       CASE
         WHEN EXISTS (SELECT 1 FROM evidence e WHERE e.claim_id = c.claim_id
                      AND e.locator_status = 'exact' AND e.capture_id IS NOT NULL) THEN 'primary_located'
         WHEN c.capture_id IS NOT NULL THEN 'primary_unlocated'
         WHEN c.origin = 'manual_research' THEN 'secondary'
         ELSE 'no_primary'
       END AS grade
FROM claim c;

-- 조회용 평면 뷰: 주장 + 상태 + 근거 등급 + 캡처 시점 + 원문 품질.
CREATE VIEW claim_detail AS
SELECT c.claim_id, c.kind, c.from_org_id, fo.canonical_name AS from_name,
       c.to_org_id, tov.canonical_name AS to_name, c.to_name_raw,
       c.task, c.task_status, c.purpose, c.origin, c.origin_detail, c.source_ref,
       s.status, g.grade,
       cap.capture_id, cap.source_url, cap.url_basis, cap.collected_at, cap.collected_at_kind,
       cap.effective_at, d.raw_path, COALESCE(d.doc_quality, 'unknown') AS doc_quality,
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

CREATE VIEW org_relations AS
SELECT from_org_id AS org_id, 'outgoing' AS direction, to_org_id AS other_org_id, claim_id FROM claim
UNION ALL
SELECT to_org_id AS org_id, 'incoming' AS direction, from_org_id AS other_org_id, claim_id FROM claim;

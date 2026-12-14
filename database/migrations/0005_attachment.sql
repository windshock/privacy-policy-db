-- 0005: policy_source.discovered_via에 'attachment'(방침 본문이 링크로 넘긴 위탁·제공 목록 PDF나 별도 페이지)를 추가한다.
CREATE TABLE policy_source_new (
  source_id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES organization(org_id),
  url TEXT NOT NULL,
  discovered_via TEXT NOT NULL CHECK (discovered_via IN
    ('legacy_header', 'footer_link', 'known_path', 'sitemap', 'app_store', 'search', 'manual', 'version_link', 'attachment')),
  domain_match INTEGER CHECK (domain_match IN (0, 1)),
  status TEXT NOT NULL CHECK (status IN ('active', 'candidate', 'rejected', 'gone')),
  note TEXT,
  UNIQUE (org_id, url)
) STRICT;
INSERT INTO policy_source_new SELECT * FROM policy_source;
DROP TABLE policy_source;
ALTER TABLE policy_source_new RENAME TO policy_source;

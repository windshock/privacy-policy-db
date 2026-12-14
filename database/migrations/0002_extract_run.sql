-- 0002: import_run.kind에 'extract'(번들에서 다시 만드는 추출 실행)를 추가한다.
-- SQLite는 CHECK를 바꿀 수 없어 테이블을 다시 만든다. DB는 항상 빈 상태에서 빌드하므로 행 이전만 하면 된다.
CREATE TABLE import_run_new (
  run_id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('legacy_json', 'case_study', 'collect', 'manual', 'extract')),
  input_path TEXT,
  input_sha256 TEXT,
  tool_version TEXT NOT NULL,
  started_at TEXT NOT NULL,
  counts_json TEXT
) STRICT;
INSERT INTO import_run_new SELECT * FROM import_run;
DROP TABLE import_run;
ALTER TABLE import_run_new RENAME TO import_run;

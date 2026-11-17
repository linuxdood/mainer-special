-- MAINER SPECIAL Sites D1 prototype. Apply in an UNPUBLISHED staging Site only.
-- No hosted database has been created by committing this migration.
CREATE TABLE IF NOT EXISTS briefing_snapshots (
  digest_sha256 TEXT PRIMARY KEY,
  slate_date_eastern TEXT NOT NULL,
  generated_at_utc TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  received_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS briefing_current (
  singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
  digest_sha256 TEXT NOT NULL REFERENCES briefing_snapshots(digest_sha256),
  slate_date_eastern TEXT NOT NULL,
  generated_at_utc TEXT NOT NULL,
  updated_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS briefing_snapshots_by_slate
  ON briefing_snapshots(slate_date_eastern, generated_at_utc);

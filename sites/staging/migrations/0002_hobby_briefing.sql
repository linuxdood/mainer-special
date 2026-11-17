-- Hobby release is independent of strict verified-briefing records.
-- Apply once to the existing D1 binding when connecting MAINER SPECIAL Sites.
CREATE TABLE IF NOT EXISTS hobby_snapshots (
  digest_sha256 TEXT PRIMARY KEY,
  slate_date_eastern TEXT NOT NULL,
  generated_at_utc TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  received_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS hobby_current (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1),
  digest_sha256 TEXT NOT NULL REFERENCES hobby_snapshots(digest_sha256),
  slate_date_eastern TEXT NOT NULL,
  generated_at_utc TEXT NOT NULL,
  updated_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS hobby_snapshots_by_day
 ON hobby_snapshots(slate_date_eastern,generated_at_utc);

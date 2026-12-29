-- Server-only OAuth state and encrypted refresh credential. No public reads.
CREATE TABLE google_oauth_attempts (
 state_hash TEXT PRIMARY KEY,
 owner_uid TEXT NOT NULL,
 verifier_encrypted TEXT NOT NULL,
 expires INTEGER NOT NULL,
 used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0,1))
);
CREATE TABLE google_oauth_connection (
 id INTEGER PRIMARY KEY CHECK(id=1),
 refresh_encrypted TEXT NOT NULL,
 updated INTEGER NOT NULL
);
CREATE INDEX google_oauth_attempt_expiry ON google_oauth_attempts(expires);
-- One controlled owner test. A claimed attempt is never resent automatically.
CREATE TABLE google_oauth_send_test (
 id INTEGER PRIMARY KEY CHECK(id=1),
 status TEXT NOT NULL CHECK(status IN ('started','accepted','failed_or_unknown')),
 started INTEGER NOT NULL,
 provider_message_id TEXT
);

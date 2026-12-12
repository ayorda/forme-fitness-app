-- Isolated, one-run Owner test. Does not grant Dashboard administrator access.
CREATE TABLE owner_test_access (
 uid TEXT PRIMARY KEY, verified_at INTEGER NOT NULL, verified_iat INTEGER NOT NULL,
 email_verified INTEGER NOT NULL CHECK(email_verified=1),
 run_id TEXT NOT NULL UNIQUE, active INTEGER NOT NULL DEFAULT 0 CHECK(active IN(0,1)),
 expires INTEGER NOT NULL DEFAULT 0, min_iat INTEGER NOT NULL DEFAULT 0,
 used_at INTEGER
);
CREATE TABLE owner_test_runs (
 id TEXT PRIMARY KEY, uid TEXT NOT NULL UNIQUE REFERENCES owner_test_access(uid) ON DELETE CASCADE,
 digest TEXT NOT NULL, created INTEGER NOT NULL, encrypted TEXT NOT NULL
);
CREATE TABLE owner_test_outbox (
 id TEXT PRIMARY KEY REFERENCES owner_test_runs(id) ON DELETE CASCADE,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN('pending','sent','retryable_failure','permanent_failure')),
 attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
 next_attempt INTEGER NOT NULL, last_attempt INTEGER, lease_until INTEGER,
 dispatch_started INTEGER NOT NULL DEFAULT 0, provider_message_id TEXT,
 accepted_at INTEGER, last_error TEXT, encrypted TEXT
);
CREATE TABLE owner_test_rate (bucket TEXT PRIMARY KEY, count INTEGER NOT NULL, expires INTEGER NOT NULL);

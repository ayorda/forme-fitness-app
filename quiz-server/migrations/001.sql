-- Private D1 database. No client SDK/rules/read endpoint exposes these tables.
PRAGMA foreign_keys = ON;
CREATE TABLE grants(uid TEXT PRIMARY KEY, expires INTEGER NOT NULL, min_iat INTEGER NOT NULL, active INTEGER NOT NULL CHECK(active IN(0,1)));
CREATE TABLE leads(id TEXT PRIMARY KEY, session TEXT NOT NULL UNIQUE, digest TEXT NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL, revision INTEGER NOT NULL DEFAULT 1, source TEXT NOT NULL, goal TEXT NOT NULL, focus TEXT NOT NULL, struggle TEXT NOT NULL, interest TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new', consultation TEXT NOT NULL DEFAULT 'none', receipt_hash TEXT NOT NULL UNIQUE, encrypted TEXT NOT NULL);
CREATE INDEX leads_created ON leads(created);
CREATE TABLE audit(id INTEGER PRIMARY KEY AUTOINCREMENT,lead_id TEXT NOT NULL,at INTEGER NOT NULL,actor TEXT NOT NULL,action TEXT NOT NULL,FOREIGN KEY(lead_id) REFERENCES leads(id) ON DELETE CASCADE);
CREATE TABLE events(session TEXT NOT NULL,type TEXT NOT NULL,question INTEGER NOT NULL,at INTEGER NOT NULL,locale TEXT NOT NULL,source TEXT NOT NULL,PRIMARY KEY(session,type,question));
CREATE INDEX events_at ON events(at);
CREATE TABLE rate(bucket TEXT PRIMARY KEY,count INTEGER NOT NULL,expires INTEGER NOT NULL);
CREATE TABLE deleted(id TEXT PRIMARY KEY,session TEXT NOT NULL UNIQUE,expires INTEGER NOT NULL);
CREATE TABLE bookings(uri TEXT PRIMARY KEY,lead_id TEXT NOT NULL,event_uri TEXT NOT NULL,created INTEGER NOT NULL,canceled INTEGER NOT NULL DEFAULT 0,updated INTEGER NOT NULL,FOREIGN KEY(lead_id) REFERENCES leads(id) ON DELETE CASCADE);
CREATE INDEX bookings_lead_state ON bookings(lead_id,canceled);
CREATE TABLE webhook_events(digest TEXT PRIMARY KEY,expires INTEGER NOT NULL);

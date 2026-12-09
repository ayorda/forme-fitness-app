-- Additive migration: preserve every existing encrypted lead and its receipt.
CREATE TABLE notification_outbox (
 id TEXT PRIMARY KEY,
 kind TEXT NOT NULL CHECK(kind IN('lead','quiz_completed_anonymous')),
 lead_id TEXT REFERENCES leads(id) ON DELETE CASCADE,
 event_session TEXT, event_type TEXT, event_question INTEGER,
 created INTEGER NOT NULL, updated INTEGER NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN('pending','sent','retryable_failure','permanent_failure')),
 attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
 next_attempt INTEGER NOT NULL, last_attempt INTEGER,
 lease_token TEXT, lease_until INTEGER,
 dispatch_started INTEGER NOT NULL DEFAULT 0,
 provider_message_id TEXT, accepted_at INTEGER, delivered_at INTEGER,
 delivery_state TEXT, delivery_event_at INTEGER,
 last_error TEXT, encrypted TEXT,
 FOREIGN KEY(event_session,event_type,event_question) REFERENCES events(session,type,question) ON DELETE CASCADE
);
CREATE INDEX notification_due ON notification_outbox(status,next_attempt);
CREATE UNIQUE INDEX notification_lead ON notification_outbox(lead_id) WHERE lead_id IS NOT NULL;

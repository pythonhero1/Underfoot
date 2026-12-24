-- ws: one visitor's private copy of the demo. team: one paying customer. Every question asked of the database names both.
CREATE TABLE workspaces (id TEXT PRIMARY KEY, made INTEGER NOT NULL);
CREATE TABLE teams (ws TEXT NOT NULL, id TEXT NOT NULL, name TEXT NOT NULL, plan TEXT NOT NULL DEFAULT 'solo', rules TEXT NOT NULL, stripe TEXT, PRIMARY KEY (ws, id));
CREATE TABLE users (ws TEXT NOT NULL, id TEXT NOT NULL, team TEXT NOT NULL, name TEXT NOT NULL, email TEXT NOT NULL, role TEXT NOT NULL CHECK (role IN ('owner', 'reviewer', 'reader')), PRIMARY KEY (ws, id), UNIQUE (ws, email));
CREATE TABLE codes (ws TEXT NOT NULL, email TEXT NOT NULL, hash TEXT NOT NULL, signup TEXT, expires INTEGER NOT NULL, tries INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (ws, email));
CREATE TABLE asks (ws TEXT NOT NULL, who TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE sessions (hash TEXT PRIMARY KEY, ws TEXT NOT NULL, user TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE invites (hash TEXT PRIMARY KEY, ws TEXT NOT NULL, team TEXT NOT NULL, id TEXT NOT NULL, email TEXT NOT NULL, role TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE contracts (ws TEXT NOT NULL, team TEXT NOT NULL, id TEXT NOT NULL, name TEXT NOT NULL, other TEXT NOT NULL, text TEXT NOT NULL, clauses TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'reviewing', added_by TEXT NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (ws, id));
-- What a team has used this month. A row stays when its contract is deleted, so deleting doesn't hand back an allowance.
CREATE TABLE uses (ws TEXT NOT NULL, team TEXT NOT NULL, contract TEXT NOT NULL, month TEXT NOT NULL, PRIMARY KEY (ws, contract));
CREATE INDEX uses_month ON uses (ws, team, month);
CREATE TABLE decisions (ws TEXT NOT NULL, contract TEXT NOT NULL, n INTEGER NOT NULL, choice TEXT NOT NULL, who TEXT NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (ws, contract, n));
CREATE TABLE comments (id INTEGER PRIMARY KEY, ws TEXT NOT NULL, contract TEXT NOT NULL, n INTEGER NOT NULL, user TEXT NOT NULL, name TEXT NOT NULL, text TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE shares (hash TEXT PRIMARY KEY, ws TEXT NOT NULL, team TEXT NOT NULL, contract TEXT NOT NULL, id TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE log (id INTEGER PRIMARY KEY, ws TEXT NOT NULL, team TEXT NOT NULL, who TEXT NOT NULL, what TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE billing_events (id TEXT PRIMARY KEY, at INTEGER NOT NULL);

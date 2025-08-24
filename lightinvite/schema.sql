-- Drop existing tables if they exist
DROP TABLE IF EXISTS rsvp_responses;
DROP TABLE IF EXISTS event_invites;

-- Event invitations table
CREATE TABLE event_invites (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  invite_token TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- RSVP responses table
CREATE TABLE rsvp_responses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  invite_id INTEGER NOT NULL,
  group_size INTEGER NOT NULL,
  created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (invite_id) REFERENCES event_invites (id)
);

-- Indexes for better performance
CREATE INDEX idx_invite_token ON event_invites(invite_token);
CREATE INDEX idx_invite_id ON rsvp_responses(invite_id);

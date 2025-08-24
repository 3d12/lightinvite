-- Test invitees
INSERT INTO event_invites (invite_token, name) VALUES
  ('ujte50NLYPy35gQLCdFbKWj5MvuCtest', 'Alice Johnson'),
  ('uOC19PRQ7jLnDLHTEb_4uRYw_Wsntest', 'Bob Smith'),
  ('1MnxMaKdG7DLQc1ufIXxWfVWPOJwtest', 'Carol Davis');

-- Test RSVP responses
INSERT INTO rsvp_responses (invite_id, group_size) VALUES
  (1, 2),  -- Alice: 2 people
  (2, 1);  -- Bob: 1 person

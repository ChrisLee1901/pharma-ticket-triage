-- Live tickets nobody has decided on yet, most pressing first.
CREATE OR REPLACE VIEW review_queue AS
SELECT r.run_id, r.ticket_id, r.route, r.urgency, r.category, r.summary, r.reasons, r.created_at, r.review_url
FROM triage_runs r
LEFT JOIN reviews v USING (run_id)
WHERE r.mode = 'live' AND v.run_id IS NULL
ORDER BY r.route = 'ESCALATE' DESC,
         array_position(ARRAY['high', 'normal', 'low'], coalesce(r.urgency, 'high')),
         r.created_at;

-- Spreads the sample account's activity over the last four weeks, so that the dates and
-- charts in the demo look like normal use. Can be run any number of times.

DELETE FROM processing_jobs j USING processing_jobs newer
WHERE newer.paper_id = j.paper_id AND newer.created_at > j.created_at;

WITH placed AS (SELECT id, row_number() OVER (ORDER BY created_at, id) AS n FROM papers)
UPDATE papers p
SET created_at = now() - make_interval(days => (29 - 3 * n)::int, mins => (41 * n)::int),
    updated_at = NULL
FROM placed WHERE placed.id = p.id;

UPDATE processing_jobs j
SET created_at = p.created_at,
    started_at = p.created_at + interval '4 seconds',
    finished_at = p.created_at + interval '4 seconds' + (j.finished_at - j.started_at)
FROM papers p WHERE p.id = j.paper_id;

WITH placed AS (SELECT id, row_number() OVER (ORDER BY created_at DESC, id) AS n FROM chat_sessions)
UPDATE chat_sessions s
SET created_at = now() - make_interval(days => (2 * n - 1)::int, mins => (53 * n)::int),
    updated_at = now() - make_interval(days => (2 * n - 1)::int, mins => (53 * n)::int)
FROM placed WHERE placed.id = s.id;

WITH placed AS (
  SELECT id, session_id, row_number() OVER (PARTITION BY session_id ORDER BY created_at, role DESC) AS n
  FROM chat_messages
)
UPDATE chat_messages m
SET created_at = s.created_at + make_interval(secs => 12 * placed.n)
FROM placed JOIN chat_sessions s ON s.id = placed.session_id
WHERE placed.id = m.id;

WITH placed AS (SELECT id, row_number() OVER (ORDER BY created_at DESC, id) AS n FROM notes)
UPDATE notes x
SET created_at = now() - make_interval(days => (3 * n - 1)::int, mins => (29 * n)::int),
    updated_at = now() - make_interval(days => (3 * n - 1)::int, mins => (17 * n)::int)
FROM placed WHERE placed.id = x.id;

WITH placed AS (SELECT id, row_number() OVER (ORDER BY created_at DESC, id) AS n FROM comparisons)
UPDATE comparisons x SET created_at = now() - make_interval(days => (4 * n)::int, hours => 2)
FROM placed WHERE placed.id = x.id;

WITH placed AS (SELECT id, row_number() OVER (ORDER BY created_at DESC, id) AS n FROM search_history)
UPDATE search_history x
SET created_at = now() - make_interval(days => (2 * n - 2)::int, mins => (71 * n)::int)
FROM placed WHERE placed.id = x.id;

WITH placed AS (SELECT id, row_number() OVER (ORDER BY created_at, id) AS n FROM ai_usage)
UPDATE ai_usage x SET created_at = now() - make_interval(days => (n % 27)::int, hours => 1)
FROM placed WHERE placed.id = x.id;

UPDATE literature_reviews SET
  created_at = now() - interval '3 days 1 hour',
  updated_at = now() - interval '3 days';
UPDATE gap_reports SET
  created_at = now() - interval '2 days 3 hours',
  completed_at = now() - interval '2 days 3 hours' + interval '2 minutes';
UPDATE research_projects SET
  created_at = now() - interval '12 days',
  updated_at = now() - interval '1 day';
UPDATE collections SET created_at = now() - interval '9 days';
UPDATE bookmarks SET created_at = now() - interval '6 days';
UPDATE reading_list_items SET created_at = now() - interval '8 days';

DELETE FROM reading_events;
INSERT INTO reading_events (id, user_id, paper_id, seconds, created_at)
SELECT gen_random_uuid(), p.user_id, p.id, 420 + (day * 7919) % 2100,
       now() - make_interval(days => day, hours => 1)
FROM generate_series(0, 24) AS day
JOIN (SELECT id, user_id, created_at, row_number() OVER (ORDER BY created_at DESC) - 1 AS n FROM papers) p
  ON p.n = (day * day) % 5 + day / 8
WHERE day % 7 NOT IN (3, 4) AND p.created_at < now() - make_interval(days => day);
UPDATE papers p
SET last_read_at = (SELECT max(created_at) FROM reading_events e WHERE e.paper_id = p.id);

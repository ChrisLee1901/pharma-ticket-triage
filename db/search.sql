-- $1: search text. Words are joined with OR because tickets rarely repeat a passage word for word.
WITH q AS (
  SELECT replace(plainto_tsquery('simple', unaccent($1))::text, '&', '|')::tsquery AS t
)
SELECT id, title, body, source_url, article_date::text, needs_human, ts_rank(tsv, q.t) AS score
FROM kb_passages, q
WHERE tsv @@ q.t
ORDER BY score DESC, id
LIMIT 3

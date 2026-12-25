"""Load kb/passages.jsonl and prompts/ into Postgres. Safe to run again."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTIVE_VERSION = "v4"  # used for live tickets


def literal(value):
    return "'" + json.dumps(value, ensure_ascii=False).replace("'", "''") + "'"


def prompt_rows():
    rows = []
    for path in sorted((ROOT / "prompts").glob("*/v*.md")):
        body = path.read_text("utf-8")
        rows.append({"stage": path.parent.name, "version": path.stem, "body": body,
                     "sha256": hashlib.sha256(body.encode()).hexdigest(), "active": path.stem == ACTIVE_VERSION})
    return rows


def seed_sql(passages, prompts):
    return f"""
SET standard_conforming_strings = on;
BEGIN;
CREATE TEMP TABLE kb AS SELECT * FROM jsonb_to_recordset({literal(passages)}::jsonb)
  AS r(id text, topic text, title text, body text, source_url text, article_date date, retrieved_date date, needs_human bool);
DELETE FROM kb_passages WHERE id NOT IN (SELECT id FROM kb);
INSERT INTO kb_passages
  SELECT *, to_tsvector('simple', unaccent(title || ' ' || body)) FROM kb
  ON CONFLICT (id) DO UPDATE SET topic = excluded.topic, title = excluded.title, body = excluded.body,
    source_url = excluded.source_url, article_date = excluded.article_date,
    retrieved_date = excluded.retrieved_date, needs_human = excluded.needs_human, tsv = excluded.tsv;

CREATE TEMP TABLE pr AS SELECT * FROM jsonb_to_recordset({literal(prompts)}::jsonb)
  AS r(stage text, version text, body text, sha256 text, active bool);
DO $$
DECLARE changed text;
BEGIN
  SELECT string_agg(stage || '/' || version, ', ') INTO changed
  FROM prompts p JOIN pr USING (stage, version)
  WHERE p.sha256 <> pr.sha256
    AND EXISTS (SELECT 1 FROM triage_runs r WHERE r.mode = 'eval' AND r.prompt_version = version);
  IF changed IS NOT NULL THEN
    RAISE EXCEPTION 'prompt % was already measured; add a new version instead of editing it', changed;
  END IF;
END $$;
INSERT INTO prompts SELECT stage, version, body, sha256, active FROM pr
  ON CONFLICT (stage, version) DO UPDATE SET body = excluded.body, sha256 = excluded.sha256, active = excluded.active;
COMMIT;
"""


def seed(psql):
    passages = [json.loads(line) for line in (ROOT / "kb/passages.jsonl").read_text("utf-8").splitlines() if line]
    prompts = prompt_rows()
    psql(seed_sql(passages, prompts))
    print(f"seeded {len(passages)} passages, {len(prompts)} prompts (live uses {ACTIVE_VERSION})")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    from bootstrap import ensure_env, psql
    env = ensure_env(ROOT / ".env")
    seed(lambda sql: psql(env, sql))

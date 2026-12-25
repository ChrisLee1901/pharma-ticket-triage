CREATE EXTENSION IF NOT EXISTS unaccent;

CREATE TABLE IF NOT EXISTS kb_passages (
  id text PRIMARY KEY,
  topic text NOT NULL,
  title text NOT NULL,
  body text NOT NULL,
  source_url text NOT NULL,
  article_date date,
  retrieved_date date NOT NULL,
  needs_human boolean NOT NULL DEFAULT false,
  tsv tsvector NOT NULL
);
CREATE INDEX IF NOT EXISTS kb_passages_tsv ON kb_passages USING gin (tsv);

CREATE TABLE IF NOT EXISTS prompts (
  stage text CHECK (stage IN ('triage', 'draft')),
  version text,
  body text NOT NULL,
  sha256 text NOT NULL,
  active boolean NOT NULL DEFAULT false,
  PRIMARY KEY (stage, version)
);

CREATE TABLE IF NOT EXISTS triage_runs (
  run_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ticket_id text NOT NULL,
  run_tag text NOT NULL,
  mode text NOT NULL CHECK (mode IN ('live', 'eval')),
  ticket_text text NOT NULL,
  prompt_version text NOT NULL,
  category text,
  urgency text,
  summary text,
  risk_flags jsonb NOT NULL DEFAULT '[]',
  needs_account_data boolean,
  search_query text,
  passage_ids jsonb NOT NULL DEFAULT '[]',
  route text NOT NULL CHECK (route IN ('SUGGEST', 'ESCALATE')),
  reasons jsonb NOT NULL DEFAULT '[]',
  reply text,
  cited_ids jsonb NOT NULL DEFAULT '[]',
  auto_eligible boolean NOT NULL DEFAULT false,
  llm_calls int NOT NULL DEFAULT 0,
  tokens_in int NOT NULL DEFAULT 0,
  tokens_out int NOT NULL DEFAULT 0,
  error_code text,
  review_url text,
  latency_ms int,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (ticket_id, run_tag)
);

CREATE TABLE IF NOT EXISTS reviews (
  run_id uuid PRIMARY KEY REFERENCES triage_runs,
  decision text NOT NULL CHECK (decision IN ('approve', 'edit', 'reject')),
  final_reply text,
  note text,
  created_at timestamptz NOT NULL DEFAULT now()
);

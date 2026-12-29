-- Which robot prepared it, and what a person should know before deciding (for example a warning).
ALTER TABLE purchases ADD COLUMN IF NOT EXISTS robot text NOT NULL DEFAULT 'script';
ALTER TABLE purchases ADD COLUMN IF NOT EXISTS notes jsonb NOT NULL DEFAULT '[]';

-- The way that the AI found through a website, so it doesn't have to search every time.
CREATE TABLE IF NOT EXISTS ways (
    site       text PRIMARY KEY,
    steps      jsonb NOT NULL,
    learned_at timestamptz NOT NULL DEFAULT now()
);

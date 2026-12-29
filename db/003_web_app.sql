-- People who may sign in to the web app.
CREATE TABLE IF NOT EXISTS users (
    email         text PRIMARY KEY,
    name          text NOT NULL,
    role          text NOT NULL CHECK (role IN ('purchasing', 'manager')),
    password_hash text NOT NULL
);

-- In the public demo, every visitor has their own purchases. Empty = no demo.
ALTER TABLE purchases ADD COLUMN IF NOT EXISTS visitor text NOT NULL DEFAULT '';

-- The same need can't be bought twice. After "stopped" or "rejected" it may be prepared again.
DROP INDEX IF EXISTS one_purchase_per_reference;
CREATE UNIQUE INDEX IF NOT EXISTS one_open_purchase_per_need
    ON purchases (visitor, reference) WHERE status NOT IN ('stopped', 'rejected');

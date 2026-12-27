-- One row per purchase: what we want, what the robot saw, who decided, what the supplier answered.
CREATE TABLE IF NOT EXISTS purchases (
    id          integer GENERATED ALWAYS AS IDENTITY (START WITH 501) PRIMARY KEY,
    reference   text NOT NULL,
    wanted      jsonb NOT NULL,
    status      text NOT NULL CHECK (status IN
                ('stopped', 'waiting', 'rejected', 'approved', 'sending', 'unclear', 'ordered')),
    reason      text NOT NULL DEFAULT '',
    page        jsonb,                     -- the last page as the robot read it: this is what gets approved
    picture     bytea,                     -- the last page as a person sees it
    decided_by  text,
    decided_at  timestamptz,
    sent_at     timestamptz,               -- when the one-time key was given out
    order_no    text,                      -- the supplier's order number
    created_at  timestamptz NOT NULL DEFAULT now(),

    -- The database itself refuses an order that nobody approved.
    CONSTRAINT approval_first CHECK (
        status NOT IN ('approved', 'sending', 'unclear', 'ordered')
        OR (decided_by IS NOT NULL AND decided_at IS NOT NULL AND page IS NOT NULL)),
    CONSTRAINT ordered_has_a_number CHECK (status <> 'ordered' OR order_no IS NOT NULL)
);

-- The same need can't be bought twice. After "stopped" or "rejected" it may be prepared again.
CREATE UNIQUE INDEX IF NOT EXISTS one_purchase_per_reference
    ON purchases (reference) WHERE status NOT IN ('stopped', 'rejected');

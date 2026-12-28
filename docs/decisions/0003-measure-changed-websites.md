# ADR 0003: Measure changed websites by what arrives at the supplier

**Status:** accepted · **Date:** 2026-12-27

## Context

The script knows the website as it is today. Websites change. Before we add an AI, we want to know
how big the problem is, and we need a fair way to see later if the AI helps.

## Decision

1. The made-up supplier gets several looks: new colors, new button names, new hidden field names, a
   pop-up, a new layout, and everything at once. Products, prices and addresses stay the same.
2. A test orders on every look by using only what a person can see. So when the robot stops, the
   reason is the robot and not a broken website.
3. We judge by the orders at the supplier, not by the robot's own report. The result is "right",
   "stopped" or "wrong".
4. "Stopped" and "wrong" are counted separately. Stopping costs Ben a few minutes. A wrong order
   costs money.
5. We do not teach the script the new names. That would only help for the changes we already know.

## Result (2026-12-27, script only, one order per look)

| Look | Result | Stopped at |
|---|---|---|
| old | right | – |
| colors | right | – |
| words | stopped | Sign in |
| hidden | stopped | Sign in |
| popup | stopped | Look at the basket |
| cards | stopped | Look at the basket |
| modern | stopped | Sign in |

One of six changed looks worked. The target in the customer brief is 80%. No wrong order arrived.

## Consequences

**Good**
- We know what the AI has to add, and the same measurement will show if it does.

**Trade-offs**
- We made the looks ourselves, so they are a sample, not proof for every real change. The final
  exam needs new looks that nobody used while building the AI part.
- The addresses of the pages stay the same in every look. If a supplier changes those, the lock
  refuses to send, and a person must update the list.

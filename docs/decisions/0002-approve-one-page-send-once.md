# ADR 0002: A person approves one exact page, and the order is sent once

**Status:** accepted · **Date:** 2026-12-27

## Context

The last click on the supplier's website creates a binding order. Three things can go wrong:

- it is clicked without a person's decision;
- the page changed between the approval and the click, for example the price;
- it is clicked twice. The dangerous case is a lost answer: the order arrived, but we see an
  error page. A program that simply tries again would order 30 chairs instead of 15.

The website can't help. It has no way to say "ignore this order if you already have it".

## Decision

1. The robot saves the last page as data and as a picture. The person approves exactly that.
2. After the approval the robot fills in the order again and compares every value with the
   approved page. Any difference ends the approval.
3. The browser's lock opens for one order only. The key is given out by the database, once per
   approval, directly before the click.
4. The binding button is clicked at most once per approval, whatever happens afterwards.
5. After the click, only the supplier's own list "My orders" counts as proof. Our reference is
   used to find the order. If we can't look, the status is "unclear", and `check` looks again later.
6. The database refuses an order without an approval, and a second purchase with the same reference.

## Consequences

**Good**
- Two programs, a crash or a lost answer can't lead to a second click.
- The approval can wait for days, because the page is checked again before sending.

**Trade-offs**
- The order is filled in twice, which takes a few more seconds.
- If the computer stops between taking the key and the click, nothing was ordered, but we only
  learn that from `check`. Then the purchase must be prepared and approved again.
- `check` waits one minute and then trusts the supplier's list. An order that shows up later than
  that would be missed.
- The person's name is only typed in for now. A real sign-in comes with the web app.

## When to change our mind

If a supplier's website has no list of orders. Then an unclear order needs a phone call.

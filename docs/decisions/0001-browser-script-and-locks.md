# ADR 0001: Use the website like a person, with a script first and locks below it

**Status:** accepted · **Date:** 2026-12-25

## Context

The supplier has no API. Orders are possible through the website or by fax. Ways to automate it:

- **An API.** Always the best choice when there is one: exact, fast, and it rarely changes
  without notice. Here there is none.
- **Sending the website's own requests without a browser.** Fast, but it depends on hidden
  details of the pages, and nobody can see what happened.
- **A script that drives a real browser.** Every click is written down in advance. Fast, free
  and always the same, but it breaks when a page changes.
- **An AI that looks at screenshots and chooses the clicks.** Can handle changed pages, but it is
  slower, costs money, and can choose a wrong button.

The last click creates a binding order, so one wrong click costs real money.

## Decision

1. Drive a real browser with Playwright.
2. A script does the normal case. Later, an AI helps only where the script gets stuck.
3. The robot stops at the last page. Code compares that page with what was wanted.
4. Two locks sit in the browser, below the robot:
   - only the supplier's website can be opened;
   - pages can be read, but something can be sent only to a short list of addresses. The address
     behind "Send binding order" is not on it.
5. When something is unexpected, the robot stops and gives a reason. It never guesses.

## Consequences

**Good**
- A wrong click can't order anything, no matter if a script or an AI made it.
- Everything can be checked afterwards: one picture per step and a report.
- The normal case needs no AI.

**Trade-offs**
- The list of allowed addresses must be found out once for every supplier.
- The lock only works if reading a page never changes anything important. On a website where a
  simple link places an order, that link must be blocked by name.
- The script stops when a page changes, until the AI part exists.

## When to change our mind

As soon as the supplier offers an API. Then the robot is no longer needed.

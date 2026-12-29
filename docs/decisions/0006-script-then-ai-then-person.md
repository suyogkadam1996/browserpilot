# ADR 0006: Script first, then the AI, then a person

**Status:** accepted · **Date:** 2026-12-28

## Context

| | Script | AI robot |
|---|---|---|
| Time to prepare an order | 2 to 3 seconds | 30 to 117 seconds |
| Cost | free | 9 pictures sent to an AI |
| Changed looks | 1 of 6 | 6 of 6 |

Free AI plans allow about 100 questions a day. A purchase needs the way twice: to prepare and to send.

## Decision

1. The script always tries first.
2. The AI robot takes over only when the script is **lost**: something is missing or built differently.
   It does not take over for other problems, such as a price above our limit or too few in stock.
   There a person must decide, and an AI must not look for a way around it.
3. The AI robot never takes over after the binding click. Then nobody knows if the order arrived,
   and a second robot could order again. `check` looks at the supplier's list instead.
4. The AI robot follows the same rules: a person approves, the page is compared with the approved
   one, one key, one click. The binding button is found by our code, by where it leads. The AI has no part in it.
5. The way that the AI found is remembered, without any values. Next time it is followed step by
   step. Where a step doesn't fit the page, the AI is asked. A remembered step passes the same
   checks as an idea of the AI, so a wrong memory can't do more than a wrong AI.
6. If the AI is lost too, a person gets the reason and the pictures.
7. The person who approves sees which robot did the work, and any warnings.

## Consequences

**Good**
- On an unchanged website, no AI is needed at all.
- After a redesign, the first order needs 9 AI calls to prepare and 2 to send. The next ones need 1 and 2.

**Trade-offs**
- After a redesign, every order starts with a failed try of the script, about 5 seconds. Somebody
  should then update the script.
- If the script stops halfway and can't empty the basket, the AI robot finds too many chairs there,
  and a person must look.
- Two robots mean more code to maintain.

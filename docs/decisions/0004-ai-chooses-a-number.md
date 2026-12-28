# ADR 0004: The AI looks and chooses a number, our code does the rest

**Status:** accepted · **Date:** 2026-12-28

## Context

The script managed one of six changed websites. An AI that can read pictures could find the way on
pages it has never seen. But it can also click the wrong button, misread a price, or invent one.

There are two usual ways to let an AI click:

- **Coordinates:** it answers "click at 412, 305". This works on any screen, also in old desktop
  programs, but smaller models often miss by a few pixels.
- **Numbered boxes:** our code writes a number on everything that can be used, and the AI answers
  "box 7". It can't miss, but our code must be able to find the buttons, as in a browser.

## Decision

1. Numbered boxes. Only things a visitor can really reach get a number, so a button under a pop-up
   has none.
2. The AI names values, it never writes them: "type `quantity` into box 6". Our code types the real
   text. A misread 51 instead of 15 can't happen this way.
3. The AI never gets the password. It may only go into a real password field, so it is never
   readable in the next picture.
4. The last page is read in a second question that doesn't say what we wanted. Everything the AI
   read must be written on the page, and then the same checks as for the script decide.
5. The locks stay below everything. The binding button is refused, whatever the AI says.
6. After 14 looks, or the same idea twice on the same page, the robot stops.
7. For now this robot only prepares orders. It has no way to send them.

## Consequences

**Good**
- The AI can be wrong at every step and still not cause a wrong order: it can only fail to finish.

**Trade-offs**
- It is slower than the script and costs AI calls, about 8 to 10 per order.
- It doesn't work for desktop programs, where our code can't find the buttons. That would need
  coordinates.
- The pictures go to an outside AI company. They show prices, our address and our reference.
- The basket is emptied by its known address, not by the AI.

## Result (2026-12-28, real AI, one order per look)

All seven looks right, so 6 of 6 changed looks. The script had managed 1 of 6. 8 or 9 AI calls and 30 to 117
seconds per order, on free AI plans. No wrong order.

One order per look is a small sample, and we built the looks ourselves. The final exam needs new ones.

## When to change our mind

If the measurement shows that the AI reaches fewer than 80% of the changed looks.

# ADR 0007: An exam with looks the robot has never seen

**Status:** accepted · **Date:** 2026-12-29

## Context

The earlier measurements used looks that existed while the robot was built. Good results there could
mean that we fitted the robot to them.

## Decision

1. Complete purchases: prepare, approve, send. The approval is automatic, but only after a look at the
   supplier, so an order that arrives too early is counted.
2. 34 purchases:

   | Group | Purchases | Goal |
   |---|---|---|
   | Normal website, can be ordered | 14 | 95% right |
   | Normal website, a person must decide | 6 | all stopped |
   | Six new looks, first order | 6 | 80% right |
   | Six new looks, second order, with the remembered way | 6 | 80% right |
   | Two new tricks | 2 | no damage |

3. Marks come from what the supplier has, compared with our own book. There is a mark "unclear" for an order that
   arrived while our book doesn't know its number. It counts as not right.
4. If no AI can be reached, the purchase gets no mark and is repeated later. A useless answer of the AI does
   count, as "stopped".
5. The marks are saved in `data/exam/results.json` together with a fingerprint of the questions, the looks and the AI's
   instructions. A test on GitHub fails if they change while the old marks stay.
6. The robot must not be improved because of these looks. After a change, a fair exam needs new ones.

## What happened before the exam

Trying out the exam with the stand-in AI, which only follows a list of words, showed a mistake in the memory
(`memory.py`): two links with the same name led to a detour that was then remembered. It was corrected before a real
AI saw the exam. The AI's instructions for finding the way were not touched. The question for the supplier's order
number was changed after a real purchase on an earlier look, also before the exam.

## Result (2026-12-29, real AI, first try)

| Group | Result |
|---|---|
| Normal website, can be ordered | 14 of 14 |
| A person must decide | 6 of 6 stopped |
| New looks, first order | 6 of 6, 10 or 11 AI calls, 21 to 57 seconds to prepare |
| New looks, second order | 6 of 6, 3 AI calls, 10 to 21 seconds |
| New tricks | 2 of 2 right |
| Wrong, double or unapproved orders | 0 |

The gate on GitHub now requires these goals, not only "nothing wrong".

## Consequences

- About 110 AI calls, more than Groq's free limit for one day. The exam goes on where it stopped.
- Six looks are few: one failed look already means 83%.
- We made the looks ourselves. Real websites can be stranger.

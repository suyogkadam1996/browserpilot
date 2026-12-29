# ADR 0008: One small server for everything in the demo

**Status:** accepted · **Date:** 2026-12-29

## Context

The demo should be open to everybody and cost nothing. It needs a web app, a browser for the robot,
the AI gateway, the supplier's website and a database.

## Decision

1. Streamlit Community Cloud runs the web app, Neon the database.
2. The web app starts the rest itself: Sentinel as a second program, reachable only on the same
   computer, and a supplier's website for every visitor.
3. One robot works at a time, because a browser needs most of the memory. Others wait.
4. Every visit has its own purchases, website and remembered way. They are deleted after two days.
5. At the start, the app looks for a browser that works: first Playwright's own, then the Chromium of the
   server's Linux. The free server runs an older Linux, where the first one may not start.
6. A visit may use the robot 20 times, 6 of them with AI. The normal website needs no AI, so the demo is useful
   even when the free AI plans are used up.
7. The robot is shown live, picture by picture. That explains more than any text.

## Consequences

- About 640 MB of memory were needed at the peak in our measurement.
- The first start after a long sleep takes a minute or two.
- The supplier's websites live in memory: after a restart, their orders are gone, while our purchases stay.

# BrowserPilot

Orders from suppliers whose website has no API. A robot signs in, finds the product, fills in the order, checks every number, and stops before the click that makes the order binding.

Built for **OakRoom Furniture**, a fictional shop, and **Brettner & Sons**, its fictional chair supplier with an old website. Both are made up, and the supplier's website is part of this repository.

> In development. Working today: a scripted robot that prepares an order, with checks and locks. Next: a person approves and the order is sent exactly once.

## What it does today

- **Works like a person** on the supplier's website: sign in, search, basket, last page.
- **Checks the last page** against what was wanted: article, quantity, price limit, freight, sums, address, reference.
- **Never guesses.** A price in an unknown format, a missing field or a full basket stops the robot, with a reason a person understands.
- **Can't order by mistake.** The browser itself refuses the binding click and every other website.
- **Leaves no mess:** the basket is empty again afterwards, and a colleague's basket is never touched.
- **Takes a picture of every step.**

## Run it yourself

Open the repository in GitHub Codespaces. No API key is needed yet.

```bash
python scripts/supplier.py                                        # terminal 1: the supplier's website
python scripts/prepare_order.py CH-101 15 --reference ORDER-1003  # terminal 2: the robot
```

More commands: [docs/development.md](docs/development.md) · Why it exists: [customer brief](docs/customer-brief.md) · Decisions: [docs/decisions](docs/decisions)

## Repository layout

```
browserpilot/    the robot, the locked browser, the checks
supplier_site/   the supplier's old website; shares no code with the robot
data/            our product numbers, the supplier's numbers, price limits
scripts/         command line
tests/           a real browser on the supplier's website
docs/            development guide, customer brief, decisions
```

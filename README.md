# BrowserPilot

Orders from suppliers whose website has no API. A robot signs in, finds the product, fills in the order and checks every number. A person approves, and only then the order is sent, exactly once.

Built for **OakRoom Furniture**, a fictional shop, and **Brettner & Sons**, its fictional chair supplier with an old website. Both are made up, and the supplier's website is part of this repository.

> In development. Working today: a scripted robot, approval by a person, safe sending, and a measurement on changed websites. Next: an AI that looks at the page and finds the way when the script can't.

## What it does today

- **Works like a person** on the supplier's website: sign in, search, basket, last page.
- **Checks the last page** against what was wanted: article, quantity, price limit, freight, sums, address, reference.
- **Never guesses.** A price in an unknown format, a missing field or a full basket stops the robot, with a reason a person understands.
- **Can't order by mistake.** The browser itself refuses the binding click and every other website.
- **Waits for a person.** The database refuses an order without an approval, and if the price changes afterwards, the approval no longer counts.
- **Orders exactly once.** Each approval is good for one click. If the answer gets lost, the robot looks in the supplier's order list instead of clicking again.
- **Leaves no mess:** the basket is empty again afterwards, and a colleague's basket is never touched.
- **Takes a picture of every step.**

## When the website changes

`scripts/measure_looks.py` lets the robot order on seven looks of the supplier's website and checks what really arrived there:

| | Right | Stopped safely | Wrong orders |
|---|---|---|---|
| The website as it always was | 1 of 1 | 0 | **0** |
| Six changed looks, script only | 1 of 6 | 5 | **0** |

A script survives new colors, but not new button names, new hidden field names, a pop-up or a new layout. It stops then, and orders nothing wrong ([ADR 0003](docs/decisions/0003-measure-changed-websites.md)).

## Run it yourself

Open the repository in GitHub Codespaces. No API key is needed yet.

```bash
python scripts/supplier.py                                       # terminal 1: the supplier's website
python scripts/setup_database.py                                 # terminal 2
python scripts/purchase.py new CH-101 15 --reference ORDER-1003  # the robot prepares the order
python scripts/purchase.py approve 501                           # a person approves, the robot sends it
```

More commands: [docs/development.md](docs/development.md) · Why it exists: [customer brief](docs/customer-brief.md) · Decisions: [docs/decisions](docs/decisions)

## Repository layout

```
browserpilot/    the robot, the locked browser, the checks, the purchase book
supplier_site/   the supplier's website and its different looks; shares no code with the robot
exam/            measures what really arrived at the supplier
db/              database tables
data/            our product numbers, the supplier's numbers, price limits
scripts/         command line
tests/           a real browser on the supplier's website, a real database
docs/            development guide, customer brief, decisions
```

# BrowserPilot

Orders from suppliers whose website has no API. A robot signs in, finds the product, fills in the order and checks every number. A person approves, and only then the order is sent, exactly once.

Built for **OakRoom Furniture**, a fictional shop, and **Brettner & Sons**, its fictional chair supplier with an old website. Both are made up, and the supplier's website is part of this repository.

> In development. Working today: a scripted robot, approval by a person, and safe sending. Next: what happens when the supplier changes the website.

## What it does today

- **Works like a person** on the supplier's website: sign in, search, basket, last page.
- **Checks the last page** against what was wanted: article, quantity, price limit, freight, sums, address, reference.
- **Never guesses.** A price in an unknown format, a missing field or a full basket stops the robot, with a reason a person understands.
- **Can't order by mistake.** The browser itself refuses the binding click and every other website.
- **Waits for a person.** The database refuses an order without an approval, and if the price changes afterwards, the approval no longer counts.
- **Orders exactly once.** Each approval is good for one click. If the answer gets lost, the robot looks in the supplier's order list instead of clicking again.
- **Leaves no mess:** the basket is empty again afterwards, and a colleague's basket is never touched.
- **Takes a picture of every step.**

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
supplier_site/   the supplier's old website; shares no code with the robot
db/              database tables
data/            our product numbers, the supplier's numbers, price limits
scripts/         command line
tests/           a real browser on the supplier's website, a real database
docs/            development guide, customer brief, decisions
```

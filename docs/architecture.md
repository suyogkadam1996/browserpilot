# Architecture

![Architecture: people, interfaces, the two robots with checks, approval and locked browser, AI models and data](images/architecture.png)

The way of a purchase, from the wish to the order, is in the [process flow](images/process-flow.png).

## Components

| File | Job |
|---|---|
| `browserpilot/purchasing.py` | Leads a purchase: script, AI robot, approval, sending, checking later |
| `browserpilot/robot.py` | The script robot: every click is written down in advance |
| `browserpilot/pilot.py` | The AI robot: looks, asks the AI, carries out its idea, reads the last page |
| `browserpilot/eyes.py` | The picture with numbered boxes and STOP signs; finds texts that speak to an AI |
| `browserpilot/memory.py` | The remembered way through a website |
| `browserpilot/browser.py` | The locked browser and its one-time key |
| `browserpilot/checks.py` | Reads prices strictly; compares the last page with what was wanted and approved |
| `browserpilot/purchases.py` | The purchase book: all SQL, all changes of status |
| `browserpilot/ai.py` | The only place that talks to an AI, through Sentinel. Checks every answer's shape |
| `browserpilot/gateway.py`, `online.py`, `demo.py` | Online only: start Sentinel, find a browser, demo accounts |
| `supplier_site/` | The supplier's website, with its designs and tricks |
| `exam/` | Starts websites for tests and measurements; marks the exam |
| `ui/app.py`, `ui/office.py` | The web app and its live view |

## One purchase on a website with a new design

```mermaid
sequenceDiagram
    participant B as Ben
    participant P as Purchasing
    participant W as Supplier's website
    participant S as Sentinel (AI)
    participant D as PostgreSQL
    participant N as Nina
    B->>P: 15 oak chairs
    P->>W: script: sign in
    W-->>P: the page looks different: lost
    loop until the last page, at most 14 times
        P->>W: take a picture, number the boxes
        P->>S: picture + goal
        S-->>P: type "quantity" into 6, click 7
        P->>P: is that allowed? does the label match?
        P->>W: type and click
    end
    P->>S: read this page (without saying what we want)
    S-->>P: article, quantity, prices, address
    P->>P: is all of it on the page? is it what we wanted?
    P->>D: save page, picture, warnings, the way
    N->>P: approve
    P->>W: fill in again, with the remembered way
    P->>P: exactly the approved page?
    P->>D: take the key (only the first one gets it)
    P->>W: the binding click, once
    P->>W: open My orders
    P->>D: ordered, with the supplier's number
```

## Status of a purchase

| Status | Meaning | What can follow |
|---|---|---|
| waiting | Prepared; a person must decide | approved, rejected |
| approved | Not sent yet, for example because the website is off | sending, stopped |
| sending | The key was given out | ordered, unclear |
| unclear | We don't know if the order arrived | ordered, stopped (after looking at the supplier) |
| ordered | Found in the supplier's list | – |
| stopped, rejected | Nothing was ordered | prepare it again |

## Security model

| Danger | Protection |
|---|---|
| A wrong click orders something | The browser refuses it without a key. The key works once |
| An order without approval | A constraint in the database |
| The same order twice | One key per approval; one open purchase per reference; never a second click |
| A page gives orders to the AI | The AI can only name values and boxes. Binding buttons have a STOP sign. See [ADR 0005](decisions/0005-tricks-on-a-page.md) |
| The AI misreads or invents a price | Everything it read must be on the page, and the sums must be right |
| The password gets lost | Never sent to the AI, typed only once and only into a password field, not in reports |
| The browser is led to another website | Only the supplier's address can be opened, also after forwarding |
| A visitor of the demo sees others' data | Every visit has its own purchases, website and remembered way |

## Data

| Table | Holds |
|---|---|
| `purchases` | Wish, page and picture as approved, decision, status, the supplier's number, notes |
| `ways` | The remembered way per website: names of fields and buttons, no values |
| `users` | People of the web app, with scrypt password hashes |

Pictures of every step are files in `runs/` (command line) or in a temporary folder for one hour (web app).

## Decisions

| # | Decision |
|---|---|
| [0001](decisions/0001-browser-script-and-locks.md) | Use the website like a person, with a script first and locks below it |
| [0002](decisions/0002-approve-one-page-send-once.md) | A person approves one exact page, and the order is sent once |
| [0003](decisions/0003-measure-changed-websites.md) | Measure by what arrives at the supplier |
| [0004](decisions/0004-ai-chooses-a-number.md) | The AI looks and chooses a number, our code does the rest |
| [0005](decisions/0005-tricks-on-a-page.md) | Limit what the AI can do, don't count on it to resist |
| [0006](decisions/0006-script-then-ai-then-person.md) | Script first, then the AI, then a person |
| [0007](decisions/0007-final-exam.md) | An exam with designs the robot has never seen |
| [0008](decisions/0008-web-app.md) | One small server for the web app, Sentinel, the robot and the supplier |

## Known limits

- The list of allowed addresses must be found out once for every supplier. If a redesign changes them, the lock refuses to send.
- `check` trusts the supplier's list after one minute. An order that shows up later would be missed.
- After a redesign, every order starts with a failed try of the script, about 5 seconds.
- The warning about texts for AIs finds only common wordings.
- In the web app, one robot works at a time. Other visitors wait.

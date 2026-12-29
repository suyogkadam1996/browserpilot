"""Buy something from the supplier.

    python scripts/purchase.py new CH-101 15 --reference ORDER-1003   Ben: the robot prepares it
    python scripts/purchase.py list                                   all purchases
    python scripts/purchase.py show 501                               what exactly would be ordered?
    python scripts/purchase.py approve 501                            Nina: yes, the robot sends it
    python scripts/purchase.py reject 501 "too expensive"             Nina: no
    python scripts/purchase.py send 501                               send an approved one that is still here
    python scripts/purchase.py check 501                              did an unclear order arrive?
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import psycopg  # noqa: E402

from browserpilot import ai, purchasing  # noqa: E402
from browserpilot.purchases import Book, NotPossible, connect  # noqa: E402
from browserpilot.robot import Report, Supplier  # noqa: E402
from browserpilot.wanted import look_up  # noqa: E402

MEANING = {
    "stopped": "STOPPED, nothing was ordered",
    "waiting": "WAITING FOR APPROVAL, nothing was ordered",
    "rejected": "REJECTED, nothing was ordered",
    "approved": "APPROVED, not sent yet",
    "sending": "BEING SENT",
    "unclear": "UNCLEAR, we don't know if the order arrived",
    "ordered": "ORDERED",
}


def show_steps(report: Report) -> None:
    print("--- What the AI robot did ---" if report.robot == "AI" else "--- What the robot did ---")
    for number, step in enumerate(report.steps, 1):
        print(f"{number}. {step}" + ("" if report.robot == "AI" else ": done"))
    if report.stopped_at:
        print(f"{len(report.steps) + 1}. {report.stopped_at}: STOPPED")
    if report.robot == "AI":
        print(f"The AI was asked {report.looks} times.")
    for note in report.notes:
        print(f"Note: {note}")
    print()


def show_purchase(book: Book, number: int) -> None:
    purchase = book.find(number)
    wanted, page = purchase.wanted, purchase.page
    print(f"--- Purchase {number} ---")
    print(f"Wanted:     {wanted.quantity} x {wanted.name}, at most {wanted.max_price} EUR each")
    if page:
        for line in page.lines:
            print(f"Order:      {line.quantity} x {line.article} at {line.price} EUR")
        print(f"Total:      {page.goods} + {page.freight} freight = {page.total} EUR, without VAT")
        print(f"Deliver to: {page.address}")
    print(f"Reference:  {wanted.reference}")
    print(f"Status:     {MEANING[purchase.status]}" + (f" as {purchase.order_no}" if purchase.order_no else ""))
    print(f"Prepared by: {'the AI robot' if purchase.robot == 'AI' else 'the script'}")
    for note in purchase.notes:
        print(f"Note:       {note}")
    if purchase.decided_by:
        print(f"Decided by: {purchase.decided_by}")
    if purchase.reason:
        print(f"Reason:     {purchase.reason}")


def next_step(book: Book, number: int) -> None:
    advice = {
        "waiting": f"Nina decides:  python scripts/purchase.py approve {number}\n"
                   f"          or:  python scripts/purchase.py reject {number} \"why\"",
        "approved": f"Try again later:  python scripts/purchase.py send {number}",
        "sending": f"In a minute:  python scripts/purchase.py check {number}",
        "unclear": f"In a minute:  python scripts/purchase.py check {number}",
        "stopped": "A person looks at the reason. Then prepare it again with \"new\".",
    }.get(book.find(number).status)
    if advice:
        print(f"\n{advice}")


parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
commands = parser.add_subparsers(dest="command", required=True)
new = commands.add_parser("new")
new.add_argument("sku", help="our product number, e.g. CH-101")
new.add_argument("quantity", type=int)
new.add_argument("--reference", required=True, help="our note on the order, e.g. ORDER-1003")
commands.add_parser("list")
for name in ("show", "approve", "reject", "send", "check"):
    command = commands.add_parser(name)
    command.add_argument("number", type=int)
    if name == "reject":
        command.add_argument("reason")
    if name in ("approve", "reject"):
        # Only a name for now. A real sign-in comes with the web app.
        command.add_argument("--by", default="Nina")
args = parser.parse_args()

load_dotenv(ROOT / ".env")
folder = ROOT / "runs" / f"{datetime.now():%Y-%m-%d_%H-%M-%S}"
try:
    book = Book(connect())
    book.conn.execute("SELECT robot FROM purchases, ways LIMIT 0")  # notice old tables before the work starts
    if args.command == "list":
        for p in book.all():
            print(f"{p.id}  {p.wanted.quantity:>3} x {p.wanted.name:<20} {p.wanted.reference:<12} "
                  f"{p.status:<9} {p.order_no or ''}")
        sys.exit()

    supplier = Supplier.from_settings()
    report = None
    if args.command == "new":
        number, report = purchasing.prepare(book, look_up(args.sku, args.quantity, args.reference), supplier, folder,
                                            ai.connect)
    else:
        number = args.number
    if args.command == "approve":
        purchasing.approve(book, number, args.by)
        print(f"{args.by} approved purchase {number}. The robot sends it now.\n")
    if args.command in ("approve", "send"):
        report = purchasing.send(book, number, supplier, folder, ai.connect)
    elif args.command == "check":
        report = purchasing.check(book, number, supplier, folder, ai.connect)
    elif args.command == "reject":
        purchasing.reject(book, number, args.by, args.reason)

    if report:
        show_steps(report)
    show_purchase(book, number)
    if report:
        if report.reason and report.reason != book.find(number).reason:
            print(f"Problem:    {report.reason}")
        print(f"Pictures:   {folder.relative_to(ROOT)}/")
    elif args.command == "show" and (picture := book.picture(number)):
        folder.mkdir(parents=True)
        (folder / f"purchase-{number}.png").write_bytes(picture)
        print(f"Picture:    {folder.relative_to(ROOT)}/purchase-{number}.png")
    next_step(book, number)
except (NotPossible, ValueError) as problem:
    sys.exit(str(problem))
except (psycopg.errors.UndefinedTable, psycopg.errors.UndefinedColumn):
    sys.exit("The tables are missing or old. Run:  python scripts/setup_database.py")

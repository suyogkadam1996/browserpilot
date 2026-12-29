"""Let the AI robot prepare one order: it looks at the pages and chooses the clicks. It never sends.

    python scripts/prepare_by_eye.py CH-101 15 --reference ORDER-1003

Needs the supplier's website and Sentinel, each in its own terminal.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from browserpilot.ai import AIUnavailable, connect  # noqa: E402
from browserpilot.pilot import Eyes, prepare_by_eye  # noqa: E402
from browserpilot.robot import Supplier  # noqa: E402
from browserpilot.wanted import look_up  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("sku", help="our product number, e.g. CH-101")
parser.add_argument("quantity", type=int)
parser.add_argument("--reference", required=True, help="our note on the order, e.g. ORDER-1003")
args = parser.parse_args()

load_dotenv(ROOT / ".env")
try:
    wanted, ask = look_up(args.sku, args.quantity, args.reference), connect()
except (ValueError, AIUnavailable) as problem:
    sys.exit(str(problem))

print(f"Wanted: {wanted.quantity} x {wanted.name}. The supplier calls it {wanted.article}.")
print("The AI is looking. With the free AI plans this can take a few minutes.\n")
folder = ROOT / "runs" / f"{datetime.now():%Y-%m-%d_%H-%M-%S}-eyes"
report = prepare_by_eye(wanted, Supplier.from_settings(), folder, Eyes(ask))

print("--- What the AI saw, and what our code did ---")
for number, step in enumerate(report.steps, 1):
    print(f"{number}. {step}")
if report.stopped_at:
    print(f"{len(report.steps) + 1}. {report.stopped_at}: STOPPED")
if report.checks:
    print("\n--- The last page ---")
    for check in report.checks:
        print(f"[{'ok' if check.ok else 'WRONG'}] {check.name}: {check.seen}")
print()
if report.ready:
    print(f"READY FOR A PERSON: total {report.total}, without VAT.")
else:
    print(f"GIVE TO A PERSON: {report.reason}")
for note in report.notes:
    print(f"Note: {note}")
print(f"Nothing was ordered. The AI was asked {report.looks} times.")
print(f"Pictures: {folder.relative_to(ROOT)}/")
sys.exit(0 if report.ready else 1)

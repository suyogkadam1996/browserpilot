"""Let the robot prepare one order on the supplier's website. It stops before sending.

    python scripts/prepare_order.py CH-101 15 --reference ORDER-1003
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from browserpilot.robot import Supplier, prepare_order  # noqa: E402
from browserpilot.wanted import look_up  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("sku", help="our product number, e.g. CH-101")
parser.add_argument("quantity", type=int)
parser.add_argument("--reference", required=True, help="our note on the order, e.g. ORDER-1003")
args = parser.parse_args()

try:
    wanted = look_up(args.sku, args.quantity, args.reference)
except ValueError as problem:
    sys.exit(str(problem))

load_dotenv(ROOT / ".env")
print(f"Wanted:  {wanted.quantity} x {wanted.name} ({wanted.sku}), at most {wanted.max_price} EUR each")
print(f"         The supplier calls it {wanted.article}\n")

folder = ROOT / "runs" / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
report = prepare_order(wanted, Supplier.from_settings(), folder)

print("--- What the robot did ---")
for number, step in enumerate(report.steps, 1):
    print(f"{number}. {step}: done")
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
print("Nothing was ordered.")
print(f"Pictures: {folder.relative_to(ROOT)}/")
sys.exit(0 if report.ready else 1)

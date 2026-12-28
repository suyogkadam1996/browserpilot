"""Start the supplier's old website. Leave it running; stop it with Ctrl+C.

    python scripts/supplier.py
    python scripts/supplier.py --look modern     a new look; all looks are in supplier_site/looks.py
    python scripts/supplier.py --trick amount    a trap for the AI; all tricks are in supplier_site/tricks.py
    python scripts/supplier.py --lose-answers    drill: orders arrive, but the answer gets lost
    python scripts/supplier.py --raise-prices    drill: every price is 10% higher
"""

import argparse
import sys
from decimal import Decimal
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from supplier_site.looks import LOOKS  # noqa: E402
from supplier_site.site import create_site  # noqa: E402
from supplier_site.tricks import TRICKS  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--look", choices=LOOKS, default="old")
parser.add_argument("--trick", choices=TRICKS)
parser.add_argument("--lose-answers", action="store_true")
parser.add_argument("--raise-prices", action="store_true")
args = parser.parse_args()

site = create_site(args.lose_answers, args.look, args.trick)
if args.raise_prices:
    for article in site.state.articles.values():
        article.price = (article.price * Decimal("1.1")).quantize(Decimal("0.01"))

print("Brettner & Sons is open: http://localhost:8200")
print("Sign in with customer no. 10482 and password oakroom-demo. Stop with Ctrl+C.")
if args.look != "old":
    print(f"NEW LOOK: {args.look}, {LOOKS[args.look].about}.")
if args.trick:
    print(f"TRICK: {TRICKS[args.trick].about}.")
if args.lose_answers:
    print("DRILL: orders arrive, but the answer gets lost.")
if args.raise_prices:
    print("DRILL: every price is 10% higher.")
uvicorn.run(site, host="127.0.0.1", port=8200, log_level="warning")

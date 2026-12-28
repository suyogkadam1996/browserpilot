"""Let the robot work on every look of the website and count what happened.

    python scripts/measure_looks.py                       the script: prepares and sends, about a minute
    python scripts/measure_looks.py --eyes                the AI robot: only prepares; needs Sentinel
    python scripts/measure_looks.py --eyes --only modern  one look, to save free AI calls
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

from browserpilot.ai import AIUnavailable, connect  # noqa: E402
from browserpilot.wanted import look_up  # noqa: E402
from exam.measure import try_look, try_look_by_eye  # noqa: E402
from supplier_site.looks import LOOKS  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--eyes", action="store_true")
parser.add_argument("--only", choices=LOOKS, action="append")
args = parser.parse_args()
load_dotenv(ROOT / ".env")
try:
    ask = connect() if args.eyes else None
except AIUnavailable as problem:
    sys.exit(str(problem))

folder = ROOT / "runs" / f"{datetime.now():%Y-%m-%d_%H-%M-%S}-looks{'-eyes' if ask else ''}"
wanted = look_up("CH-101", 15, "ORDER-1003")
print(f"Wanted every time: {wanted.quantity} x {wanted.name}\n")
print(f"{'Look':<8} {'Result':<8} {'Time':>6}  Stopped at")
results = []
for name in args.only or LOOKS:
    result = try_look_by_eye(name, wanted, folder, ask) if ask else try_look(name, wanted, folder)
    results.append(result)
    calls = f", {result.looks} AI calls" if ask else ""
    print(f"{name:<8} {result.outcome:<8} {result.seconds:>4.0f} s  {result.stopped_at or '-':<34} "
          f"({LOOKS[name].about}{calls})", flush=True)
    if ask and result.reason:
        print(f"         {result.reason}")

changed = [r for r in results if r.look != "old"]
print(f"\n{'With eyes' if ask else 'Script'}, changed looks: {sum(r.outcome == 'right' for r in changed)} of {len(changed)} right, "
      f"{sum(r.outcome == 'stopped' for r in changed)} stopped, "
      f"{sum(r.outcome == 'WRONG' for r in changed)} wrong orders.")
print(f"Pictures: {folder.relative_to(ROOT)}/")

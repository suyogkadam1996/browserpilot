"""The final exam. Needs Sentinel; starts its own websites and uses its own database.

    python scripts/exam.py            take the exam, or go on where it stopped
    python scripts/exam.py --report   only show the results
    python scripts/exam.py --restart  forget all marks and start again

About 110 AI calls. If the free AI plans have none left, run it again tomorrow: finished purchases
are not repeated.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from browserpilot import ai  # noqa: E402
from browserpilot.purchases import NotPossible  # noqa: E402
from exam import final  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--report", action="store_true")
parser.add_argument("--restart", action="store_true")
args = parser.parse_args()

load_dotenv(ROOT / ".env")
if args.restart:
    final.RESULTS.unlink(missing_ok=True)
results = final.load()
if results["fingerprint"] != final.fingerprint():
    sys.exit("The exam or the AI's instructions changed, so the old marks don't count. Use --restart.")
marks = results["marks"]


def say(name: str, mark: final.Mark) -> None:
    good = mark.outcome == mark.expected or (mark.expected == "any" and mark.outcome in ("right", "stopped"))
    print(f"{'ok ' if good else 'NO '} {name:<32} {mark.outcome:<8} {mark.seconds:>5.0f} s  {mark.calls:>2} AI calls")
    if not good:
        print(f"     {mark.reason}")
    sys.stdout.flush()


if not args.report:
    folder = ROOT / "runs" / f"{datetime.now():%Y-%m-%d_%H-%M-%S}-exam"
    print(f"{len(final.names())} purchases, {len(marks)} already done. Pictures: {folder.relative_to(ROOT)}/\n")
    try:
        ai.connect()  # notice a missing Sentinel now, not in the middle
        final.run(folder, ai.connect, say, marks, lambda: final.save(results))
    except (final.NoAI, ai.AIUnavailable) as problem:
        print(f"\nPAUSED, no AI available: {problem}")
        print("What is done is saved. Run the same command again later, or tomorrow.")
    except NotPossible as problem:
        sys.exit(str(problem))

print(f"\n--- Results ({len(marks)} of {len(final.names())} purchases) ---")
for goal in final.summary(marks):
    print(f"[{'x' if goal.reached else ' '}] {goal.name:<48} {goal.result:<9} goal: {goal.target}")

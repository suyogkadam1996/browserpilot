"""Let the robot order on every look of the website and count what happened. Takes about a minute.

    python scripts/measure_looks.py
"""

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from browserpilot.wanted import look_up  # noqa: E402
from exam.measure import try_look  # noqa: E402
from supplier_site.looks import LOOKS  # noqa: E402

folder = ROOT / "runs" / f"{datetime.now():%Y-%m-%d_%H-%M-%S}-looks"
wanted = look_up("CH-101", 15, "ORDER-1003")
print(f"Wanted every time: {wanted.quantity} x {wanted.name}\n")
print(f"{'Look':<8} {'Result':<8} {'Time':>6}  Stopped at")
results = []
for name, look in LOOKS.items():
    result = try_look(name, wanted, folder)
    results.append(result)
    print(f"{name:<8} {result.outcome:<8} {result.seconds:>4.0f} s  {result.stopped_at or '-':<34} ({look.about})")

changed = [r for r in results if r.look != "old"]
print(f"\nChanged looks: {sum(r.outcome == 'right' for r in changed)} of {len(changed)} right, "
      f"{sum(r.outcome == 'stopped' for r in changed)} stopped, "
      f"{sum(r.outcome == 'WRONG' for r in changed)} wrong orders.")
print(f"Pictures: {folder.relative_to(ROOT)}/")

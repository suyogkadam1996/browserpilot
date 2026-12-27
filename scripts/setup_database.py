"""Create the tables. Safe to run again: nothing gets deleted.

    python scripts/setup_database.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from browserpilot.purchases import NotPossible, connect, create_tables  # noqa: E402

try:
    with connect() as conn:
        create_tables(conn)
except NotPossible as problem:
    sys.exit(str(problem))
print("The database is ready.")

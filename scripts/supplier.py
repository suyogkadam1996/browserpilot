"""Start the supplier's old website. Leave it running; stop it with Ctrl+C.

    python scripts/supplier.py
"""

import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from supplier_site.site import create_site  # noqa: E402

print("Brettner & Sons is open: http://localhost:8200")
print("Sign in with customer no. 10482 and password oakroom-demo. Stop with Ctrl+C.")
uvicorn.run(create_site(), host="127.0.0.1", port=8200, log_level="warning")

"""Finds a browser that works on this computer. In a codespace and on GitHub, Playwright's own
browser is installed. Free web hosting has an old Linux where it may not start, so there we also try
the Chromium that comes with that Linux (packages.txt).
"""

import os
import shutil
import subprocess
import sys

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright


class NoBrowser(Exception):
    """No browser starts here."""


def find_browser() -> str:
    """Returns which one is used. Sets BROWSER_PATH if it is not Playwright's own."""
    if _starts(os.environ.get("BROWSER_PATH")):
        return "the browser that is already installed"
    try:
        # Takes a minute at the first start, and nothing afterwards.
        subprocess.run([sys.executable, "-m", "playwright", "install", "--only-shell", "chromium"],
                       check=True, capture_output=True, timeout=300)
        if _starts(None):
            return "Playwright's own browser"
    except (subprocess.SubprocessError, OSError):
        pass
    for name in ("chromium", "chromium-browser", "google-chrome"):
        if (path := shutil.which(name)) and _starts(path):
            os.environ["BROWSER_PATH"] = path
            return f"the server's own {name}"
    raise NoBrowser("No browser could be started on this server.")


def _starts(path: str | None) -> bool:
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=path)
            page = browser.new_page()
            page.set_content("<p>works</p>")
            works = page.inner_text("p") == "works" and page.screenshot().startswith(b"\x89PNG")
            browser.close()
            return works
    except BrowserError:
        return False

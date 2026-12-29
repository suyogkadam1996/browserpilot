"""Take the small pictures of the website's looks for the web app (ui/looks).

    python scripts/make_look_pictures.py
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from exam.running_site import RunningSite  # noqa: E402

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    for look in ("old", "modern", "german", "busy"):
        site = RunningSite(look).start()
        site.oakroom.read_message = True
        page = browser.new_page(viewport={"width": 800, "height": 520})
        page.goto(site.url)
        page.locator("input[type=text]").first.fill("10482")
        page.locator("input[type=password]").fill("oakroom-demo")
        page.locator("input[type=password]").press("Enter")
        page.wait_for_load_state()
        page.goto(f"{site.url}/article/S-2040-E")
        page.screenshot(path=ROOT / "ui" / "looks" / f"{look}.png")
        site.stop()
    browser.close()
print("ui/looks: done")

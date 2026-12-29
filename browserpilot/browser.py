"""A browser with locks. Whatever the robot clicks, the browser itself refuses some things.

  Lock 1  Only the supplier's website can be opened.
  Lock 2  Reading pages is allowed. SENDING something is only allowed to the few addresses in
          MAY_SEND_TO. "Send binding order" is not one of them, so a wrong click there does nothing.

There is one key for lock 2. It opens the way for ONE single order and is then used up. The robot
gets it only for a purchase that a person approved (purchases.py: take_key).

The locks sit under the robot, not inside it. A mistake in the robot (later: a wrong idea of the
AI) can't switch them off.
"""

import os
from contextlib import contextmanager
from urllib.parse import urlsplit

from playwright.sync_api import Page, Route, sync_playwright

MAY_SEND_TO = {"/login", "/basket/add", "/basket/clear"}
BINDING = "/order/send"
PATIENCE = 5_000  # wait at most this many milliseconds for anything on a page


class LockedPage:
    """One browser tab, plus a list of what the locks refused."""

    def __init__(self, page: Page, site: str):
        self.page = page
        self.site = site.rstrip("/")
        self.refused: list[str] = []
        self._orders_allowed = 0
        page.context.route("**/*", self._decide)

    def allow_one_order(self) -> None:
        self._orders_allowed = 1

    def _decide(self, route: Route) -> None:
        request = route.request
        problem = self.problem_with(request.method, request.url)
        if problem and self._orders_allowed and request.method == "POST" and request.url == self.site + BINDING:
            self._orders_allowed -= 1  # used up before the order leaves: a second click is refused
            problem = None
        if problem:
            self.refused.append(problem)
            route.abort("blockedbyclient")
        else:
            route.continue_()

    def problem_with(self, method: str, url: str) -> str | None:
        """What the locks would say about this request. None means it is allowed."""
        address = urlsplit(url)
        if f"{address.scheme}://{address.netloc}" != self.site:
            return f"open another website ({address.netloc})"
        if method != "GET" and address.path not in MAY_SEND_TO:
            return f"send something to {address.path}"
        return None


@contextmanager
def locked_browser(site: str):
    """Open the browser for one job and always close it again."""
    host = urlsplit(site).hostname
    with sync_playwright() as playwright:
        # BROWSER_PATH: another Chromium than Playwright's own one, see browserpilot/online.py
        browser = playwright.chromium.launch(executable_path=os.environ.get("BROWSER_PATH") or None, args=[
            # Lock 1 a second time, deeper: the browser can't find the address of any other
            # website. This also covers pages that forward the visitor somewhere else.
            f"--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE {host}",
            "--no-proxy-server",  # a proxy would look up addresses for us and go around the rule above
        ])
        try:
            context = browser.new_context(
                viewport={"width": 1000, "height": 700},
                accept_downloads=False,
                service_workers="block",  # they could send requests past our locks
            )
            context.set_default_timeout(PATIENCE)
            yield LockedPage(context.new_page(), site)
        finally:
            browser.close()

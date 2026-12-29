"""The robot: does Ben's work on the supplier's website, up to the last page.

This first version follows a script: every click is written down here in advance. It is fast,
costs nothing and always does the same. Its weakness: it only knows the website as it looks today.

After every click it waits for the heading of the next page. Otherwise a slow website could make it
read the previous page by mistake.

It has three jobs:
  prepare_order   fill everything in, read the last page, empty the basket again. Never sends.
  send_order      the same way again, for a purchase that a person approved. Sends once.
  look_for_order  only look in "My orders", when we don't know if an order arrived.

When anything is not as expected, it stops and says why.
"""

import json
import os
from collections.abc import Callable
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from pathlib import Path

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import TimeoutError as TookTooLong

from browserpilot.browser import LockedPage, locked_browser
from browserpilot.checks import Check, LastPage, Line, compare, differences, read_number, read_price
from browserpilot.wanted import Wanted


# Somebody may watch the robot, like the web app. Called after every step with the report so far
# and the folder with the pictures. Every thread has its own watcher, or none.
watcher: ContextVar[Callable[["Report", Path], None] | None] = ContextVar("watcher", default=None)


class Stopped(Exception):
    """The robot doesn't go on. The text is for a person."""


class Lost(Stopped):
    """The page is not as expected, so this robot can't find its way. Another one may."""


@dataclass(frozen=True)
class Supplier:
    site: str
    customer_no: str
    password: str = field(repr=False)  # never shown when this object is printed
    remembered_as: str = ""            # under this name the way is remembered; normally the address

    @property
    def memory(self) -> str:
        return self.remembered_as or self.site

    @classmethod
    def from_settings(cls) -> "Supplier":
        # The defaults only work on the made-up website in supplier_site/.
        # A real password belongs in a secret, never in the code.
        return cls(
            os.environ.get("SUPPLIER_URL", "http://localhost:8200"),
            os.environ.get("SUPPLIER_CUSTOMER_NO", "10482"),
            os.environ.get("SUPPLIER_PASSWORD", "oakroom-demo"),
        )


@dataclass
class Report:
    """What happened in one run."""
    wanted: Wanted
    steps: list[str] = field(default_factory=list)      # finished steps
    pictures: list[str] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)
    page: LastPage | None = None
    stopped_at: str = ""
    reason: str = ""
    notes: list[str] = field(default_factory=list)
    lost: bool = False       # stopped only because the website looks different
    changed: bool = False    # the page is not the one that was approved
    clicked: bool = False    # the binding button was clicked: from here on it may be a real order
    order_no: str = ""       # found in "My orders"
    robot: str = "script"    # or "AI"
    ai_down: bool = False    # no AI could be reached; says nothing about how good it is
    looks: int = 0           # how often an AI was asked; 0 for the script
    none_found: bool = False  # "My orders" was open, and our order was not there

    @property
    def total(self) -> str:
        return f"{self.page.total} EUR" if self.page else ""

    @property
    def ready(self) -> bool:
        """Ready for a person: the robot reached the last page and every check is ok."""
        return not self.reason and bool(self.checks) and all(c.ok for c in self.checks)

    def save(self, folder: Path) -> None:
        text = json.dumps({"ready": self.ready, **asdict(self)}, indent=2, default=str, ensure_ascii=False)
        (folder / "report.json").write_text(text, encoding="utf-8")


def prepare_order(wanted: Wanted, supplier: Supplier, folder: Path) -> Report:
    """Fill in the order on the supplier's website and stop before the binding click."""
    return _work(wanted, supplier, folder, Robot.walk_to_last_page)


def send_order(wanted: Wanted, approved: LastPage, take_key: Callable[[], bool],
               supplier: Supplier, folder: Path) -> Report:
    """Fill in the approved order again and send it. take_key says yes only once per purchase."""
    def job(robot: "Robot") -> None:
        robot.walk_to_last_page()
        robot.compare_with_approved(approved)
        robot.send(take_key)
        robot.find_my_order()
    return _work(wanted, supplier, folder, job)


def look_for_order(wanted: Wanted, supplier: Supplier, folder: Path) -> Report:
    """Did an earlier order arrive? Changes nothing on the website."""
    return _work(wanted, supplier, folder, Robot.find_my_order)


def _work(wanted: Wanted, supplier: Supplier, folder: Path, job: Callable[["Robot"], None]) -> Report:
    folder.mkdir(parents=True, exist_ok=True)
    report = Report(wanted)
    with locked_browser(supplier.site) as locked:
        robot = Robot(locked, report, folder)
        try:
            robot.sign_in(supplier)
            job(robot)
        except Stopped as problem:
            report.reason, report.lost = str(problem), isinstance(problem, Lost)
        finally:
            robot.tidy_up()
    report.save(folder)
    return report


class Robot:
    def __init__(self, locked: LockedPage, report: Report, folder: Path):
        self.locked, self.page = locked, locked.page
        self.report, self.wanted, self.folder = report, report.wanted, folder
        self.put_something_in = False

    # --- Preparing ----------------------------------------------------------------------

    def walk_to_last_page(self) -> None:
        self.not_ordered_yet()
        self.look_at_basket()
        self.find_article()
        self.put_in_basket()
        self.open_last_page()

    def sign_in(self, supplier: Supplier) -> None:
        with self.step("Sign in"):
            self.page.goto(supplier.site)
            self.page.fill("input[name=f_custno]", supplier.customer_no)
            self.page.fill("input[name=f_pass]", supplier.password)
            self.page.click("input[value='Sign in']")
            wrong = self.page.get_by_text("CUSTOMER NO. OR PASSWORD WRONG")
            self.page.get_by_text("MAIN MENU").or_(wrong).wait_for()
            if wrong.count():
                raise Stopped("The supplier did not accept our customer number or password.")

    def not_ordered_yet(self) -> None:
        with self.step("Look in My orders"):
            if found := self.my_orders():
                self.report.changed = True
                raise Stopped(f"The supplier already has an order for {self.wanted.reference}: {', '.join(found)}.")

    def look_at_basket(self) -> None:
        with self.step("Look at the basket"):
            self.page.click("a[href='/basket']")
            self.page.get_by_text("ORDER BASKET").wait_for()
            if not self.page.get_by_text("THE BASKET IS EMPTY").count():
                raise Stopped("There is already something in the basket. Maybe a colleague is "
                              "working on an order, so I didn't touch it.")

    def find_article(self) -> None:
        with self.step("Find the article"):
            self.page.click("a[href='/search']")
            self.page.fill("input[name=q]", self.wanted.article)
            self.page.click("input[value='Search']")
            results = self.page.locator("table[summary='Search results']")
            results.or_(self.page.get_by_text("NOTHING FOUND")).wait_for()
            link = results.get_by_role("link", name=self.wanted.article, exact=True)
            if link.count() != 1:
                raise Stopped(f"The supplier doesn't list article {self.wanted.article}.")
            link.click()
            price = read_price(self.beside("Price per piece"))
            stock = read_number(self.beside("In stock"))
            if price > self.wanted.max_price:
                raise Stopped(f"Too expensive: {price} EUR, our limit is {self.wanted.max_price} EUR.")
            if stock < self.wanted.quantity:
                raise Stopped(f"The supplier has only {stock} pieces, we need {self.wanted.quantity}.")

    def put_in_basket(self) -> None:
        with self.step("Put it in the basket"):
            self.page.fill("input[name=f_qty]", str(self.wanted.quantity))
            self.put_something_in = True  # set before the click: it may work even if we see an error
            self.page.click("input[value='Put in basket']")
            self.page.get_by_text("ORDER BASKET").wait_for()

    def open_last_page(self) -> None:
        with self.step("Open the last page and check it"):
            self.page.fill("input[name=f_ref]", self.wanted.reference)
            self.page.click("input[value='Continue to order']")
            self.page.get_by_text("CHECK YOUR ORDER").wait_for()
            last = self.report.page = LastPage(
                self.lines(), read_price(self.beside("Goods")), read_price(self.beside("Freight")),
                read_price(self.beside("Total")), self.beside("Delivery address"), self.beside("Your reference"))
            self.report.checks = compare(self.wanted, last)
            wrong = [c.name for c in self.report.checks if not c.ok]
            if wrong:
                raise Stopped(f"The last page is not what we wanted. Failed: {', '.join(wrong)}.")

    # --- Sending ------------------------------------------------------------------------

    def compare_with_approved(self, approved: LastPage) -> None:
        with self.step("Compare with what was approved"):
            if changes := differences(approved, self.report.page):
                self.report.changed = True
                raise Stopped(f"The order changed after the approval ({'; '.join(changes)}).")

    def send(self, take_key: Callable[[], bool]) -> None:
        with self.step("Send the order"):
            button = self.binding_button()  # before the key: without a button we don't need one
            if not take_key():
                raise Stopped("This purchase is not approved any more, or it is already being sent.")
            self.locked.allow_one_order()
            self.report.clicked = True
            try:
                self.press(button)
            except BrowserError:
                # Never click again. The order may have arrived, and only the answer got lost.
                self.report.notes.append("The supplier's answer was not clear, so I looked in My orders.")

    def binding_button(self) -> str:
        """Where the one button is that really orders."""
        button = "input[value='Send binding order']"
        self.page.locator(button).wait_for()
        return button

    def press(self, button: str) -> None:
        self.page.click(button)
        self.page.get_by_text("THANK YOU FOR YOUR ORDER").wait_for()

    def find_my_order(self) -> None:
        """The only proof that counts: the supplier's own list of our orders."""
        with self.step("Find the order in My orders"):
            found = self.my_orders()
            self.report.none_found = not found
            if len(found) != 1:
                raise Stopped(f"I found {len(found)} orders for {self.wanted.reference} in My orders.")
            self.report.order_no = found[0]

    def my_orders(self) -> list[str]:
        """The supplier's numbers of all orders with our reference."""
        self.page.goto(f"{self.locked.site}/orders")
        table = self.page.locator("table[summary='My orders']")
        table.or_(self.page.get_by_text("NO ORDERS")).wait_for()
        rows = [row.locator("td").all_inner_texts() for row in table.locator("tr").all()[1:]]
        return [cells[0].strip() for cells in rows if cells[2].strip() == self.wanted.reference]

    # --- Afterwards ---------------------------------------------------------------------

    def tidy_up(self) -> None:
        """Leave the website as we found it: empty basket, signed out."""
        try:
            if self.put_something_in:
                self.page.goto(f"{self.locked.site}/basket")
                mine = [(self.wanted.article, self.wanted.quantity)]
                there = [(line.article, line.quantity) for line in self.lines()]
                if there == mine:
                    self.page.click("input[value='Empty basket']")
                    self.page.get_by_text("THE BASKET IS EMPTY").wait_for()
                elif there:  # somebody else's things are in there too
                    self.report.notes.append("I left the basket as it is. Please look at it.")
            self.page.goto(f"{self.locked.site}/logout")
        except (BrowserError, ValueError):
            if self.put_something_in:
                self.report.notes.append("I could not empty the basket. Please look at it.")

    # --- Small helpers --------------------------------------------------------------------

    @contextmanager
    def step(self, name: str):
        """Around each step: turn every problem into a clear stop, and take a picture."""
        try:
            yield
            if self.locked.refused:
                raise Stopped(f"The lock refused to {self.locked.refused[-1]}.")
            self.report.steps.append(name)
        except Stopped:
            self.report.stopped_at = name
            raise
        except TookTooLong as problem:
            self.report.stopped_at = name
            raise Lost("Something I expected is not on the page. Did the website change?") from problem
        except ValueError as problem:
            self.report.stopped_at = name
            raise Lost(f"I can't read the page: {problem}.") from problem
        except BrowserError as problem:
            self.report.stopped_at = name
            if self.locked.refused:
                raise Stopped(f"The lock refused to {self.locked.refused[-1]}.") from problem
            if "net::ERR" in str(problem):  # the browser's own words for "no connection"
                raise Stopped("I can't open the website. Is it running?") from problem
            raise Lost("The page is not built as I expected. Did the website change?") from problem
        finally:
            self.take_picture(name)
            if watch := watcher.get():
                watch(self.report, self.folder)

    def take_picture(self, name: str) -> None:
        file = f"{len(self.report.pictures) + 1}-{name.lower().replace(' ', '-')}.png"
        try:
            self.page.screenshot(path=self.folder / file, full_page=True)
            self.report.pictures.append(file)
        except BrowserError:
            pass  # a missing picture must not hide the real problem

    def beside(self, label: str) -> str:
        """The text in the table cell to the right of a label."""
        return self.page.locator(f"//td[normalize-space()='{label}']/following-sibling::td[1]").inner_text().strip()

    def lines(self) -> list[Line]:
        """The rows of the order table, without its header."""
        rows = self.page.locator("table[summary='Order lines'] tr").all()[1:]
        cells = [row.locator("td").all_inner_texts() for row in rows]
        return [Line(c[0].strip(), read_number(c[2]), read_price(c[3])) for c in cells]

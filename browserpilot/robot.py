"""The robot: does Ben's work on the supplier's website, up to the last page.

This first version follows a script: every click is written down here in advance. It is fast,
costs nothing and always does the same. Its weakness: it only knows the website as it looks today.

After every click it waits for the heading of the next page. Otherwise a slow website could make it
read the previous page by mistake.

It never sends the order. It fills everything in, reads the last page, takes pictures, and
empties the basket again. When anything is not as expected, it stops and says why.
"""

import json
import os
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import TimeoutError as TookTooLong

from browserpilot.browser import LockedPage, locked_browser
from browserpilot.checks import Check, LastPage, Line, compare, read_number, read_price
from browserpilot.wanted import Wanted


class Stopped(Exception):
    """The robot doesn't go on. The text is for a person."""


@dataclass(frozen=True)
class Supplier:
    site: str
    customer_no: str
    password: str = field(repr=False)  # never shown when this object is printed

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
    total: str = ""
    stopped_at: str = ""
    reason: str = ""
    notes: list[str] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        """Ready for a person: the robot reached the last page and every check is ok."""
        return not self.reason and bool(self.checks) and all(c.ok for c in self.checks)

    def save(self, folder: Path) -> None:
        text = json.dumps({"ready": self.ready, **asdict(self)}, indent=2, default=str, ensure_ascii=False)
        (folder / "report.json").write_text(text, encoding="utf-8")


def prepare_order(wanted: Wanted, supplier: Supplier, folder: Path) -> Report:
    """Fill in the order on the supplier's website and stop before the binding click."""
    folder.mkdir(parents=True, exist_ok=True)
    report = Report(wanted)
    with locked_browser(supplier.site) as locked:
        robot = Robot(locked, report, folder)
        try:
            robot.sign_in(supplier)
            robot.look_at_basket()
            robot.find_article()
            robot.put_in_basket()
            robot.open_last_page()
        except Stopped as problem:
            report.reason = str(problem)
        finally:
            robot.tidy_up()
    report.save(folder)
    return report


class Robot:
    def __init__(self, locked: LockedPage, report: Report, folder: Path):
        self.locked, self.page = locked, locked.page
        self.report, self.wanted, self.folder = report, report.wanted, folder
        self.put_something_in = False

    # --- The five steps ---------------------------------------------------------------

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
            last = LastPage(self.lines(), read_price(self.beside("Goods")), read_price(self.beside("Freight")),
                            read_price(self.beside("Total")), self.beside("Delivery address"),
                            self.beside("Your reference"))
            self.report.checks = compare(self.wanted, last)
            self.report.total = f"{last.total} EUR"
            wrong = [c.name for c in self.report.checks if not c.ok]
            if wrong:
                raise Stopped(f"The last page is not what we wanted. Failed: {', '.join(wrong)}.")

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
            raise Stopped("Something I expected is not on the page. Did the website change?") from problem
        except ValueError as problem:
            self.report.stopped_at = name
            raise Stopped(f"I can't read the page: {problem}.") from problem
        except BrowserError as problem:
            self.report.stopped_at = name
            if self.locked.refused:
                raise Stopped(f"The lock refused to {self.locked.refused[-1]}.") from problem
            raise Stopped("I can't open the website. Is it running?") from problem
        finally:
            self.take_picture(name)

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

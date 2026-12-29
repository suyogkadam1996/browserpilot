"""What the web app needs around the robot: a supplier's website for every visitor, one robot at a
time, and a live view of its work."""

import shutil
import tempfile
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

import streamlit as st

from browserpilot.robot import Report, watcher
from exam.running_site import RunningSite

MOST_SITES = 20       # one small website per visitor; the oldest is closed when there are more
PICTURES = Path(tempfile.gettempdir()) / "browserpilot-pictures"


class RobotBusy(Exception):
    """Another visitor's robot is working. A browser needs a lot of memory, so only one runs at a time."""


class Street:
    """All supplier websites that are open now, one per visitor."""

    def __init__(self):
        self._sites: OrderedDict[str, RunningSite] = OrderedDict()
        self._change = threading.Lock()
        self._robot = threading.Lock()

    def site_of(self, visitor: str) -> RunningSite:
        with self._change:
            if visitor not in self._sites:
                while len(self._sites) >= MOST_SITES:
                    self._sites.popitem(last=False)[1].stop()
                self._sites[visitor] = RunningSite().start()
            self._sites.move_to_end(visitor)
            return self._sites[visitor]

    @contextmanager
    def robot(self, patience: float = 90) -> Iterator[None]:
        if not self._robot.acquire(timeout=patience):
            raise RobotBusy("Another visitor's robot is still working. Please try again in a minute.")
        try:
            yield
        finally:
            self._robot.release()


@contextmanager
def drill(site: RunningSite, name: str) -> Iterator[None]:
    """Something goes wrong at the supplier, exactly while the robot sends."""
    before = {number: article.price for number, article in site.articles.items()}
    try:
        if name == "prices":
            for article in site.articles.values():
                article.price = (article.price * Decimal("1.1")).quantize(Decimal("0.01"))
        site.app.state.lose_answers = name == "answer"
        yield
    finally:
        site.app.state.lose_answers = False
        for number, price in before.items():
            site.articles[number].price = price


@contextmanager
def live_view(title: str) -> Iterator[None]:
    """Shows every picture and step while the robot works."""
    with st.status(title, expanded=True) as status:
        left, right = st.columns([3, 2])
        picture, steps = left.empty(), right.empty()

        def show(report: Report, folder: Path) -> None:
            if report.pictures:
                picture.image(str(folder / report.pictures[-1]))
            who = "👁️ The AI robot" if report.robot == "AI" else "⚙️ The script"
            lines = [f"{number}. {step}" for number, step in enumerate(report.steps, 1)]
            if report.stopped_at:
                lines.append(f"✋ {report.stopped_at}")
            steps.code("\n".join([who, *lines]), language=None, wrap_lines=True)

        before = watcher.set(show)
        try:
            yield
        finally:
            watcher.reset(before)
        status.update(label="The robot is finished", state="complete", expanded=False)


def new_folder(visitor: str) -> Path:
    """For the pictures of one job. Old ones are deleted."""
    PICTURES.mkdir(exist_ok=True)
    for old in PICTURES.iterdir():
        if time.time() - old.stat().st_mtime > 3600:
            shutil.rmtree(old, ignore_errors=True)
    return Path(tempfile.mkdtemp(prefix=f"{visitor[:8]}-", dir=PICTURES))


def pictures_of(folder: Path) -> list[Path]:
    """All pictures of a job in the order they were taken: first the script's, then the AI's."""
    return sorted(folder.rglob("*.png"), key=lambda file: file.stat().st_mtime)


Job = Callable[[Path], Report]

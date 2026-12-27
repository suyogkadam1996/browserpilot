"""A real supplier website and a real, separate database for the tests. Both are new for every test."""

import asyncio
import os
import socket
import threading
import time

import psycopg
import pytest
import uvicorn

from browserpilot.purchases import Book, connect, create_tables
from browserpilot.robot import Supplier
from supplier_site.site import create_site


class RunningSite:
    def __init__(self):
        self.app = create_site()
        self.delay = 0.0  # seconds before each answer
        with socket.socket() as finder:
            finder.bind(("127.0.0.1", 0))
            self.port = finder.getsockname()[1]
        self.url = f"http://localhost:{self.port}"
        self._server = uvicorn.Server(uvicorn.Config(
            self._answer, interface="asgi3", host="127.0.0.1", port=self.port, log_level="error"))
        self._thread = threading.Thread(target=self._server.run, daemon=True)

    async def _answer(self, scope, receive, send):
        if scope["type"] == "http":
            await asyncio.sleep(self.delay)
        await self.app(scope, receive, send)

    def start(self):
        self._thread.start()
        end = time.time() + 10
        while not self._server.started:
            assert time.time() < end, "the supplier's website did not start"
            time.sleep(0.02)
        return self

    def stop(self):
        self._server.should_exit = True
        self._thread.join(5)

    @property
    def oakroom(self):
        """Our account as the supplier sees it: basket and orders."""
        return self.app.state.customers["10482"]

    @property
    def articles(self):
        return self.app.state.articles


@pytest.fixture
def site():
    running = RunningSite().start()
    yield running
    running.stop()


@pytest.fixture
def supplier(site):
    return Supplier(site.url, "10482", "oakroom-demo")


@pytest.fixture(scope="session")
def database_url():
    """An own database, so the tests never touch your purchases."""
    main = os.environ["DATABASE_URL"]
    with psycopg.connect(main, autocommit=True) as conn:
        conn.execute("DROP DATABASE IF EXISTS browserpilot_test WITH (FORCE)")
        conn.execute("CREATE DATABASE browserpilot_test")
    return main.rpartition("/")[0] + "/browserpilot_test"


@pytest.fixture
def book(database_url):
    with connect(database_url) as conn:
        conn.execute("DROP TABLE IF EXISTS purchases")
        create_tables(conn)
        yield Book(conn)

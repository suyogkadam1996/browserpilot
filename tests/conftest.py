"""A real supplier website and a real, separate database for the tests. Both are new for every test."""

import os

import psycopg
import pytest

from browserpilot import browser
from browserpilot.purchases import Book, connect, create_tables
from browserpilot.robot import Supplier
from exam.running_site import RunningSite


@pytest.fixture(autouse=True)
def less_patience(monkeypatch):
    """Many tests wait until the script gives up. Here the website is fast, so 2 seconds are enough."""
    monkeypatch.setattr(browser, "PATIENCE", 2_000)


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
        conn.execute("DROP TABLE IF EXISTS purchases, ways, users")
        create_tables(conn)
        yield Book(conn)

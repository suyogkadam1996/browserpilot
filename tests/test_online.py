"""The online start-up. The real start of Sentinel is rehearsed by hand, not here."""

import importlib.util

import pytest

from browserpilot import online
from browserpilot.gateway import direct_address, other_database

NEON = "postgresql://me:se-pooler.cret@ep-cool-sun-123{}.us-east-2.aws.neon.tech/neondb?sslmode=require"


def test_neon_is_always_used_directly():
    """The password in this example contains "-pooler." too, and must not change."""
    assert direct_address(NEON.format("-pooler")) == NEON.format("")
    assert direct_address(NEON.format("")) == NEON.format("")


@pytest.mark.parametrize("url", ["postgresql://a:b@db:5432/x", "postgresql://a:b@my-pooler.example/x", ""])
def test_other_addresses_stay_as_they_are(url):
    assert direct_address(url) == url


def test_other_database_keeps_the_settings():
    assert other_database(NEON.format(""), "sentinel") == NEON.format("").replace("/neondb?", "/sentinel?")


@pytest.mark.parametrize("library", ["fastapi", "uvicorn", "httpx", "yaml", "psycopg", "psycopg_pool"])
def test_everything_that_sentinel_needs_is_installed(library):
    """Online, Sentinel runs with our libraries. httpx was missing once."""
    assert importlib.util.find_spec(library)


def test_the_installed_browser_is_used():
    assert online.find_browser() == "the browser that is already installed"


def test_the_second_browser_is_used_when_the_first_does_not_start(monkeypatch):
    monkeypatch.setenv("BROWSER_PATH", "")
    monkeypatch.setattr(online, "_starts", lambda path: path == "/usr/bin/chromium")
    monkeypatch.setattr(online.subprocess, "run", lambda *args, **kwargs: None)
    monkeypatch.setattr(online.shutil, "which", lambda name: "/usr/bin/chromium" if name == "chromium" else None)
    assert online.find_browser() == "the server's own chromium"
    assert online.os.environ["BROWSER_PATH"] == "/usr/bin/chromium"


def test_no_browser_at_all(monkeypatch):
    monkeypatch.setattr(online, "_starts", lambda path: False)
    monkeypatch.setattr(online.subprocess, "run", lambda *args, **kwargs: None)
    with pytest.raises(online.NoBrowser):
        online.find_browser()

"""The public demo: made-up people, and cleaning up after visitors."""

import psycopg

from browserpilot.users import User, save_user

PASSWORD = "browserpilot-demo"  # shown on the sign-in page: the demo holds only made-up data
ACCOUNTS = [User("ben@oakroom.example", "Ben", "purchasing"), User("nina@oakroom.example", "Nina", "manager")]


def prepare_accounts(conn: psycopg.Connection) -> None:
    for user in ACCOUNTS:
        save_user(conn, user, PASSWORD)


def way_name(visitor: str) -> str:
    """Every visitor teaches the robot themselves, so nobody sees a way that somebody else found."""
    return f"visit {visitor}"


def forget_old_visits(conn: psycopg.Connection) -> None:
    conn.execute("DELETE FROM purchases WHERE visitor <> '' AND created_at < now() - interval '2 days'")
    conn.execute("DELETE FROM ways WHERE site LIKE 'visit %' AND learned_at < now() - interval '2 days'")

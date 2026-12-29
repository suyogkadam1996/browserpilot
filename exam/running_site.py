"""Start a supplier website inside this program, on a free port. For the tests, the measurements and the web app."""

import asyncio
import socket
import threading
import time

import uvicorn

from supplier_site.site import create_site


class RunningSite:
    def __init__(self, look: str = "old", trick: str | None = None):
        self.app = create_site(look=look, trick=trick)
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

    def start(self) -> "RunningSite":
        self._thread.start()
        end = time.time() + 10
        while not self._server.started:
            if time.time() > end:
                raise RuntimeError("The supplier's website did not start.")
            time.sleep(0.02)
        return self

    def change(self, look: str, trick: str | None = None) -> None:
        """The same shop with its orders, at the same address, looks different from now on."""
        old = self.app.state
        self.app = create_site(look=look, trick=trick, shop=(old.articles, old.customers))
        self.oakroom.read_message = False

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(5)

    @property
    def oakroom(self):
        """Our account as the supplier sees it: basket and orders."""
        return self.app.state.customers["10482"]

    @property
    def articles(self):
        return self.app.state.articles

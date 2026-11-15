"""Heartbeat and Colab keepalive.

The training process itself keeps the Colab kernel busy. This thread writes a heartbeat file every
minute so the 8-minute watchdog can distinguish a live run from a dead one, and it optionally pings
a URL every 8 minutes when one is configured.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path


class Keepalive:
    def __init__(self, path: Path, *, interval: int = 60, ping_url: str | None = None) -> None:
        self.path = path
        self.interval = interval
        self.ping_url = ping_url
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self.state: dict[str, object] = {"step": 0, "loss": None, "started": time.time()}

    def start(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._thread.start()
        self.write()

    def update(self, **values: object) -> None:
        self.state.update(values)

    def write(self) -> None:
        payload = dict(self.state)
        payload["heartbeat"] = time.time()
        payload["alive"] = True
        self.path.write_text(json.dumps(payload) + "\n", encoding="utf-8")

    def _run(self) -> None:
        last_ping = 0.0
        while not self._stop.wait(self.interval):
            self.write()
            if self.ping_url and time.time() - last_ping >= 480:
                try:
                    urllib.request.urlopen(self.ping_url, timeout=10)  # noqa: S310
                    last_ping = time.time()
                except Exception:  # noqa: BLE001
                    pass

    def stop(self) -> None:
        self._stop.set()
        self.state["alive"] = False
        self.write()

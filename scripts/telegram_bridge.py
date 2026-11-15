"""Telegram inbox bridge: authorised chat messages become agent instructions.

The bridge only accepts messages whose ``chat.id`` equals ``TELEGRAM_CHAT_ID``. Everything else is
ignored. ``drain`` advances a local offset so each message is delivered once; ``init`` discards
pre-existing updates; ``send`` posts a reply.

A cron task calls ``drain`` every two minutes, so a message sent while the owner is away becomes a
prompt in the active session within roughly two minutes.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data" / "telegram_state.json"
INBOX = ROOT / "data" / "telegram_inbox.jsonl"
SECRETS = Path(os.path.expanduser("~/.config/kilo/secrets/telegram.env"))


def _config() -> tuple[str, str]:
    values: dict[str, str] = {}
    for line in SECRETS.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values["TELEGRAM_BOT_TOKEN"], values["TELEGRAM_CHAT_ID"]


def _api(token: str, method: str, params: dict[str, object] | None = None) -> dict[str, object]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params or {}).encode()
    last: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, data=data, timeout=35) as response:  # noqa: S310
                return json.loads(response.read())
        except Exception as error:  # noqa: BLE001
            last = error
            time.sleep(1 + attempt * 2)
    raise RuntimeError(f"Telegram API failed after retries: {last}")


def _state() -> dict[str, object]:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"offset": 0, "initialised": False}


def _save(state: dict[str, object]) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def init() -> dict[str, object]:
    token, chat = _config()
    payload = _api(token, "getUpdates", {"timeout": 0, "limit": 100})
    updates = payload.get("result", [])
    offset = max((int(item["update_id"]) for item in updates), default=0) + 1
    _save({"offset": offset, "initialised": True, "chat_id": chat})
    return {"discarded": len(updates), "offset": offset}


def drain() -> list[dict[str, object]]:
    token, chat = _config()
    state = _state()
    if not state.get("initialised"):
        init()
        state = _state()
    payload = _api(
        token,
        "getUpdates",
        {"offset": int(state["offset"]), "timeout": 0, "limit": 100, "allowed_updates": '["message"]'},
    )
    fresh: list[dict[str, object]] = []
    for item in payload.get("result", []):
        state["offset"] = int(item["update_id"]) + 1
        message = item.get("message") or {}
        sender_chat = (message.get("chat") or {}).get("id")
        text = message.get("text")
        if sender_chat is None or str(sender_chat) != str(chat) or not text:
            continue
        record = {
            "update_id": item["update_id"],
            "received": datetime.now(timezone.utc).isoformat(),
            "from": (message.get("from") or {}).get("username"),
            "text": text,
        }
        fresh.append(record)
        INBOX.parent.mkdir(parents=True, exist_ok=True)
        with INBOX.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    _save(state)
    return fresh


def send(text: str) -> str:
    token, chat = _config()
    payload = _api(
        token,
        "sendMessage",
        {"chat_id": chat, "text": text, "disable_web_page_preview": True},
    )
    return "sent" if payload.get("ok") else "failed"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("drain")
    send_parser = sub.add_parser("send")
    send_parser.add_argument("text")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command == "init":
        print(json.dumps(init()))
    elif args.command == "drain":
        messages = drain()
        if messages:
            for message in messages:
                print(json.dumps(message, ensure_ascii=False))
        else:
            print("NO_NEW_MESSAGES")
    else:
        print(send(args.text))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

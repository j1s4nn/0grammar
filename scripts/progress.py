"""Percentage and ETA reporter for 0grammar phases.

Reads ``progress.json`` plus an optional job heartbeat and prints a one-screen status. With
``--telegram`` it posts the same line to the configured Telegram chat, so every update carries a
percentage and ETA instead of a vague "still running".

Examples::

    python scripts/progress.py
    python scripts/progress.py --phase P1 --telegram
    python scripts/progress.py --json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRESS = ROOT / "progress.json"


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _human(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60:02d}s"
    return f"{seconds // 3600}h {(seconds % 3600) // 60:02d}m"


def _job_status(job: dict[str, object], now: datetime) -> dict[str, object]:
    heartbeat_path = ROOT / str(job.get("heartbeat", ""))
    if not heartbeat_path.exists():
        return {"label": job.get("label"), "status": job.get("status", "pending"), "percent": 0.0}
    heartbeat = json.loads(heartbeat_path.read_text(encoding="utf-8"))
    done = int(heartbeat.get("words") or heartbeat.get("step") or 0)
    total = job.get("total_units")
    started = _parse(str(heartbeat.get("started") or job.get("started") or "")) or None
    elapsed = (now - started).total_seconds() if started else None
    percent = min(99.9, 100.0 * done / total) if total else 0.0
    eta = None
    if percent > 0 and elapsed is not None:
        eta = elapsed * (100.0 - percent) / max(percent, 0.1)
    return {
        "label": job.get("label"),
        "status": heartbeat.get("stage", job.get("status", "running")),
        "documents": done,
        "total": total,
        "percent": round(percent, 1),
        "elapsed": _human(elapsed) if elapsed else None,
        "eta": _human(eta) if eta is not None else None,
        "tokens_per_second": heartbeat.get("tokens_per_second"),
    }


def report(phase: str | None = None) -> dict[str, object]:
    payload = json.loads(PROGRESS.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    selected = phase or payload["active_phase"]
    phases: dict[str, object] = {}
    for key, info in payload["phases"].items():
        tasks = info["tasks"]
        done = sum(1 for value in tasks.values() if value)
        total = len(tasks)
        start = _parse(str(info.get("started") or ""))
        elapsed = (now - start).total_seconds() if start else None
        percent = 100.0 * done / total if total else 0.0
        eta = None
        if start and done and done < total:
            eta = elapsed * (total - done) / done if elapsed else None
        phases[key] = {
            "title": info["title"],
            "done": done,
            "total": total,
            "percent": round(percent, 1),
            "eta": _human(eta) if eta else None,
            "status": "complete" if done == total else ("wip" if start else "pending"),
        }
    jobs = {
        key: _job_status(job, now)
        for key, job in payload.get("jobs", {}).items()
        if job.get("status") in {"pending", "running"}
    }
    return {"active": selected, "phases": phases, "jobs": jobs}


def text(report_data: dict[str, object]) -> str:
    active = report_data["active"]
    phase = report_data["phases"][active]
    lines = [
        f"0grammar {active}: {phase['percent']:.1f}% ({phase['done']}/{phase['total']} tasks)"
        + (f" · ETA {phase['eta']}" if phase["eta"] else "")
    ]
    for job in report_data["jobs"].values():
        piece = f"{job['label']}: {job['percent']:.1f}%"
        if job.get("documents"):
            piece += f" ({job['documents']:,}" + (f"/{job['total']:,}" if job.get("total") else "") + ")"
        if job.get("eta"):
            piece += f" · ETA {job['eta']}"
        if job.get("tokens_per_second"):
            piece += f" · {job['tokens_per_second']:.0f} words/s"
        lines.append(piece)
    return "\n".join(lines)


def telegram(message: str) -> str:
    env_path = Path(os.path.expanduser("~/.config/kilo/secrets/telegram.env"))
    config: dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip()
    token = config["TELEGRAM_BOT_TOKEN"]
    chat = config["TELEGRAM_CHAT_ID"]
    data = urllib.parse.urlencode(
        {"chat_id": chat, "text": message, "disable_web_page_preview": True}
    ).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=30) as response:  # noqa: S310
        return "sent" if json.loads(response.read())["ok"] else "failed"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--telegram", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    data = report(args.phase)
    message = text(data)
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(message)
    if args.telegram:
        print(telegram(message))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))

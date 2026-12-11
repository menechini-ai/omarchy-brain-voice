"""What each Claude Code turn cost, in the only numbers the plan shows.

`claude -p --output-format json` reports `usage`, `num_turns` and
`total_cost_usd` on every turn. On a subscription the dollar figure is not
billed, but it is computed from the same tokens the plan counts, so it is the
closest thing to a meter that exists: "the voice felt expensive today" becomes
a number instead of a feeling.

The file is owner-only and holds no prompt, no reply and no transcript — only
counts.
"""

from __future__ import annotations

import json
import os
import time

from .config import STATE_DIR

USAGE_FILE = STATE_DIR / "usage.json"


def _zero() -> dict:
    return {"turns": 0, "model_turns": 0, "input": 0, "output": 0,
            "cache_read": 0, "cache_write": 0, "usd": 0.0}


def _empty(day: str) -> dict:
    return {"day": day, "today": _zero(), "last": None}


def _read(day: str) -> dict:
    """Today's record, or a fresh one. A corrupt file is not worth an error."""
    try:
        data = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _empty(day)
    if not isinstance(data, dict) or data.get("day") != day:
        return _empty(day)
    # A hand-edited or half-written file must not take the daemon down with it.
    today = data.get("today")
    if not isinstance(today, dict):
        return _empty(day)
    merged = _zero()
    for key in merged:
        value = today.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            merged[key] = value
    data["today"] = merged
    return data


def _write(data: dict) -> None:
    USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = USAGE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(USAGE_FILE)


def _number(value) -> float:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def record(report: dict, *, model: str = "", now: float | None = None) -> dict:
    """Account one turn's `--output-format json` report. Never raises.

    Accounting must not be the reason a spoken answer is lost, so anything
    unexpected in the report is treated as zero.
    """
    now = time.time() if now is None else now
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    data = _read(day)
    counts = report.get("usage") if isinstance(report, dict) else None
    counts = counts if isinstance(counts, dict) else {}
    entry = {
        "at": now,
        "model": model,
        "model_turns": int(_number(report.get("num_turns"))),
        "input": int(_number(counts.get("input_tokens"))),
        "output": int(_number(counts.get("output_tokens"))),
        "cache_read": int(_number(counts.get("cache_read_input_tokens"))),
        "cache_write": int(_number(counts.get("cache_creation_input_tokens"))),
        "usd": round(float(_number(report.get("total_cost_usd"))), 6),
        "duration_ms": int(_number(report.get("duration_ms"))),
    }
    today = data["today"]
    today["turns"] += 1
    for key in ("model_turns", "input", "output", "cache_read", "cache_write"):
        today[key] += entry[key]
    today["usd"] = round(today["usd"] + entry["usd"], 6)
    data["last"] = entry
    try:
        _write(data)
    except OSError:
        pass
    return data


def summary(now: float | None = None) -> dict:
    """Today's totals and the last turn, for `status` and `doctor`."""
    now = time.time() if now is None else now
    return _read(time.strftime("%Y-%m-%d", time.localtime(now)))

"""The sample: drawn, fetched slowly and measured, under the registration (D5, D8).

    python -m poc.others.sample index     # the numbers of the library's free workflows
    python -m poc.others.sample fetch     # in the drawn order, until enough are eligible
    python -m poc.others.sample measure   # var/others/sample → poc/others/records/sample.json

What is fetched stays under var/. Committed are a workflow's number, its hash and its figures. A
run that stops is started again, and goes on with the same workflows."""

from __future__ import annotations

import http.client
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import measure as m

ROOT = Path(__file__).resolve().parents[2]
VAR = ROOT / "var" / "others"
RECORDS = Path(__file__).resolve().parent / "records"
REGISTRATION = ROOT / "poc" / "others-registration.json"
API = "https://api.n8n.io/api/templates"
PAUSE = 1.0  # seconds between two requests
TRIES = 5
GONE = "gone"  # what is kept for a number that the library lists and does not have

Get = Callable[[str], Any]


class Stopped(SystemExit):
    """The library does not answer. Nothing is skipped for that: who is in the sample would then
    rest on the network."""


def web(url: str) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "research-script"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def ask(get: Get, url: str, pause: float) -> Any:
    """An answer, or `GONE`. After each failure it waits longer, and at last it stops."""
    for n in range(TRIES):
        time.sleep(pause * 4**n if n else pause)
        try:
            return get(url)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return GONE
        except (OSError, ValueError, http.client.HTTPException):
            pass
    raise Stopped(f"stopped: no answer after {TRIES} tries. Start it again later")


def write(at: Path, value: Any, indent: int | None = None) -> None:
    """Whole or not at all."""
    at.parent.mkdir(parents=True, exist_ok=True)
    part = at.with_name(at.name + ".part")
    part.write_text(json.dumps(value, indent=indent) + "\n")
    os.replace(part, at)


def _say(started: float, done: int, of: int, what: str) -> None:
    print(f"{time.monotonic() - started:6.0f}s  {done}/{of}  {what}", flush=True)


def index(get: Get = web, pause: float = PAUSE, rows: int = 100) -> dict[str, Any]:
    """The numbers of every free workflow, in order. A page may shift while it is read, so the list
    is read twice, each number is kept once, and the two readings are held to each other. The
    library counts some workflows that it never gives, so its own count is only a rough check."""
    (total, one, free), (_, two, more) = (_read(get, pause, rows) for _ in range(2))
    every = one | two
    if len(one ^ two) > 0.001 * len(every):
        raise Stopped(f"stopped: two readings of the list differ by {len(one ^ two)} workflows")
    if abs(len(every) - total) > 0.05 * total:
        raise Stopped(f"stopped: {len(every)} workflows were seen, and the library says {total}")
    return {"said": total, "seen": len(every), "in one reading": len(one ^ two),
            "free": sorted(free | more)}  # fmt: skip


def _read(get: Get, pause: float, rows: int) -> tuple[int, set[int], set[int]]:
    """What the library says it has, and the numbers it gives: all, and the free ones."""
    free: set[int] = set()
    every: set[int] = set()
    page, pages, total, started = 1, 1, 0, time.monotonic()
    while page <= pages:
        got = ask(get, f"{API}/search?rows={rows}&page={page}", pause)
        if got == GONE:
            raise Stopped("stopped: the library has no such page")
        total = got["totalWorkflows"]
        pages = -(-total // rows)
        every |= {w["id"] for w in got["workflows"]}
        free |= {w["id"] for w in got["workflows"] if not w.get("price")}
        _say(started, page, pages, f"pages, {len(free)} free workflows")
        page += 1
    return total, every, free


def order(numbers: list[int], seen: list[int], seed: int) -> list[int]:
    """Those not seen before, in an order that the seed fixes."""
    left = sorted(set(numbers) - set(seen))
    random.Random(seed).shuffle(left)
    return left


def fetch(
    drawn: list[int], folder: Path, wanted: int, most: int, get: Get = web, pause: float = PAUSE
) -> list[dict]:
    """One after another, until `wanted` are eligible or `most` were asked for. A workflow that is
    there already is not asked for again."""
    rows: list[dict] = []
    good, started = 0, time.monotonic()
    for number in drawn[:most]:
        at = folder / f"{number}.json"
        if not at.exists():
            got = ask(get, f"{API}/workflows/{number}", pause)
            for key in ("workflow", "workflow"):
                got = got.get(key) if isinstance(got, dict) else None
            write(at, got if isinstance(got, dict) else GONE)
        data = json.loads(at.read_text())
        if data == GONE:
            rows.append({"number": number, "set aside": "not there"})
            continue
        why = m.set_aside(data)
        good += why is None
        rows.append(
            {"number": number, "hash": m.digest(data)} | ({"set aside": why} if why else {})
        )
        _say(started, good, wanted, f"eligible, of {len(rows)} fetched")
        if good == wanted:
            break
    return rows


def measured(rows: list[dict], folder: Path) -> list[dict]:
    out, started = [], time.monotonic()
    for r in rows:
        if "set aside" in r:
            out.append(r)
            continue
        data = json.loads((folder / f"{r['number']}.json").read_text())
        if m.digest(data) != r["hash"]:
            raise SystemExit(f"stopped: workflow {r['number']} is not what was fetched")
        out.append({**r, **m.measure(data)})
        _say(started, len(out), len(rows), "measured")
    return out


def main(args: list[str]) -> None:
    from .registration import approved

    draw = approved()["sample"]
    if args == ["index"]:
        write(RECORDS / "index.json", index())
    elif args == ["fetch"]:
        numbers = json.loads((RECORDS / "index.json").read_text())["free"]
        rows = fetch(order(numbers, draw["seen"], draw["seed"]), VAR / "sample",
                     draw["wanted"], draw["most"])  # fmt: skip
        write(RECORDS / "drawn.json", {"library": len(numbers), "drawn": rows}, indent=1)
    elif args == ["measure"]:
        got = json.loads((RECORDS / "drawn.json").read_text())
        got["drawn"] = measured(got["drawn"], VAR / "sample")
        write(RECORDS / "sample.json", got, indent=1)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

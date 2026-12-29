"""The sample: drawn, fetched slowly and measured, under the registration (D5, D8).

    python -m poc.others.sample index     # the numbers of the library's free workflows
    python -m poc.others.sample fetch     # in the drawn order, until enough are eligible
    python -m poc.others.sample measure   # var/others/sample → poc/others/records/sample.json

What is fetched stays under var/. Committed are a workflow's number, its hash and its figures."""

from __future__ import annotations

import json
import random
import sys
import time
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

Get = Callable[[str], Any]


def web(url: str) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "research-script"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def _say(started: float, done: int, of: int, what: str) -> None:
    print(f"{time.monotonic() - started:6.0f}s  {done}/{of}  {what}", flush=True)


def index(get: Get = web, pause: float = PAUSE, rows: int = 100) -> list[int]:
    """The numbers of every free workflow, in order. Pages shift if one is added meanwhile, so
    each is kept once."""
    found: set[int] = set()
    page, pages, started = 1, 1, time.monotonic()
    while page <= pages:
        got = get(f"{API}/search?rows={rows}&page={page}")
        pages = -(-got["totalWorkflows"] // rows)
        found |= {w["id"] for w in got["workflows"] if not w.get("price")}
        _say(started, page, pages, f"pages, {len(found)} free workflows")
        page += 1
        time.sleep(pause)
    return sorted(found)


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
    folder.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    good, started = 0, time.monotonic()
    for number in drawn[:most]:
        at = folder / f"{number}.json"
        if not at.exists():
            try:
                got = get(f"{API}/workflows/{number}")
            except OSError as e:
                rows.append({"number": number, "failed": type(e).__name__})
                continue
            at.write_text(json.dumps(got["workflow"]["workflow"]))
            time.sleep(pause)
        data = json.loads(at.read_text())
        ok = m.eligible(data)
        good += ok
        rows.append({"number": number, "hash": m.digest(data), "eligible": ok})
        _say(started, good, wanted, f"eligible, of {len(rows)} fetched")
        if good == wanted:
            break
    return rows


def measured(rows: list[dict], folder: Path) -> list[dict]:
    out = []
    for r in rows:
        if not r.get("eligible"):
            out.append(r)
            continue
        data = json.loads((folder / f"{r['number']}.json").read_text())
        assert m.digest(data) == r["hash"], r["number"]
        out.append({**r, **m.measure(data)})
    return out


def main(args: list[str]) -> None:
    from .registration import approved

    reg = approved()
    draw = reg["sample"]
    RECORDS.mkdir(exist_ok=True)
    if args == ["index"]:
        VAR.mkdir(parents=True, exist_ok=True)
        (VAR / "index.json").write_text(json.dumps(index()))
    elif args == ["fetch"]:
        numbers = json.loads((VAR / "index.json").read_text())
        rows = fetch(order(numbers, draw["seen"], draw["seed"]), VAR / "sample",
                     draw["wanted"], draw["most"])  # fmt: skip
        (RECORDS / "drawn.json").write_text(
            json.dumps({"library": len(numbers), "drawn": rows}, indent=1) + "\n"
        )
    elif args == ["measure"]:
        got = json.loads((RECORDS / "drawn.json").read_text())
        got["drawn"] = measured(got["drawn"], VAR / "sample")
        (RECORDS / "sample.json").write_text(json.dumps(got, indent=1) + "\n")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

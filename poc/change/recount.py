"""The shares counted again, from the kept lines alone (measure-change-review 6.2).

    uv run --group poc python -m poc.change.recount <a run's directory>

It shares no code with `mistakes.py` or `measured.py`, and holds the report to what it finds."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def recount(at: Path, cap: int) -> dict:
    judged: dict[tuple[str, int], dict[str, str]] = {}
    for line in (at / "readings.jsonl").read_text().splitlines():
        r = json.loads(line)
        if not r["control"]:
            for i in r["stands_for"]:
                judged.setdefault((r["request"], i), {})[r["model"]] = r["fate"]
    out: dict = {}
    for path in sorted(at.glob("*/alterations.jsonl")):
        name, silent = path.parent.name, []
        for line in path.read_text().splitlines():
            if len(silent) == cap:
                break
            row = json.loads(line)
            if "acts" in row:
                silent.append(row)  # up to the cap, whether it counts or not
        out[name] = {}
        for harm in ("both", "either"):
            n = nothing = no_contract = quiet = quiet_bad = 0
            for row in silent:
                if row["stops"]:
                    continue  # it stops the run in some case, and is told of there
                a, b = judged[name, row["index"]].values()
                counted = {a, b} <= {"harmful", "harmless"}
                bad = counted and (a == b == "harmful" if harm == "both" else "harmful" in (a, b))
                if not row["checks"] and counted:
                    quiet += 1
                    quiet_bad += bad
                if bad:
                    n += 1
                    no_contract += not row["contracts"]
                    nothing += not row["contracts"] and not row["checks"]
            out[name][harm] = {"S1": [n, nothing], "S2": [n, no_contract], "S4": [quiet, quiet_bad]}
    return out


def differs(report: dict, counted: dict) -> list[str]:
    said = {n: {h: {k: list(v) for k, v in f[h]["counts"].items()} for h in ("both", "either")}
            for n, f in report["by request"].items()}  # fmt: skip
    return [f"{n}: the report has {said.get(n)}, the recount {counted.get(n)}"
            for n in sorted({*said, *counted}) if said.get(n) != counted.get(n)]  # fmt: skip


def main(argv: list[str]) -> int:
    at, cap = Path(argv[0]), int(argv[1]) if len(argv) > 1 else 40
    wrong = differs(json.loads((at / "report.json").read_text()), recount(at, cap))
    print("\n".join(wrong) or "the recount agrees")
    return bool(wrong)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

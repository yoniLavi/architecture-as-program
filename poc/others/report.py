"""The outcomes of the registration, from the records alone (D4, D6)."""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Iterable, Mapping
from statistics import median
from typing import Any

SIZES = {"8 to 12": (8, 12), "13 to 20": (13, 20), "21 or more": (21, 10**6)}
NEAR, CLEARLY, NOTHING, REFUSED = 0.55, 0.85, 0.95, 0.5
READINGS = {
    "refused": "more than half were refused: no figure is claimed for the library",
    "little use": "contracts shorten almost nothing: the line holds, and is of little use here",
    "near ours": "the share to read is near ours, so ours is not a fact about our graphs alone",
    "longer": "longer than ours, and contracts still shorten the wiring's list clearly",
    "between": "longer than ours, and contracts shorten the wiring's list by little",
}
PRIORS = {
    "expected": {
        "base": [6.5, 3.2],
        "worth": 10,
        "because": "a median between 0.55 and 0.80: such workflows are mostly chains, and nobody "
        "wrote them to be checked. It counts as much as 10 workflows",
    },
    "wide": {"base": [1, 1], "worth": 2, "because": "any share alike, counting as 2 workflows"},
}


def shares(rows: Iterable[dict], key: str = "listed", over: str = "steps") -> list[list[float]]:
    """For each workflow, the share for each of its destinations."""
    return [[d[key] / (d[over] if over != "steps" else r["steps"]) for d in r["destinations"]]
            for r in rows if r.get("destinations")]  # fmt: skip


def _median(pairs: list[tuple[float, float]]) -> float:
    pairs.sort()
    half, so_far = sum(w for _, w in pairs) / 2, 0.0
    for value, weight in pairs:
        so_far += weight
        if so_far >= half:
            return value
    return pairs[-1][0]


def once(of: list[list[float]]) -> float:
    """The median over destinations, each workflow counting once however many it has."""
    return _median([(v, 1 / len(one)) for one in of for v in one])


def belief(of: list[list[float]], prior: Mapping[str, Any], draws: int = 4000, seed: int = 7):
    """Draws of the library's median share, by a Dirichlet process: any distribution of shares, one
    workflow counting as one however many destinations it has a share for, and a prior that counts
    as `worth` workflows. With nothing seen, it is the prior."""
    rng, (a, b), worth = random.Random(seed), prior["base"], prior["worth"]
    pieces = 40  # the prior's part, in this many pieces
    out = []
    for _ in range(draws):
        pairs = [
            (rng.betavariate(a, b), rng.gammavariate(worth / pieces, 1)) for _ in range(pieces)
        ]
        for one in of:
            weight = rng.gammavariate(1, 1) / len(one)
            pairs += [(v, weight) for v in one]
        out.append(_median(pairs))
    return sorted(out)


def _summary(draws: list[float]) -> dict[str, float]:
    n = len(draws)
    return {
        "middle": round(draws[n // 2], 3),
        "from": round(draws[int(0.05 * n)], 3),
        "to": round(draws[int(0.95 * n)], 3),
        "near ours": round(sum(d <= NEAR for d in draws) / n, 3),
    }


def reading(refused: float, share: float, shortened: float) -> str:
    """The first of the readings that fits, fixed beforehand."""
    if refused > REFUSED:
        return "refused"
    if shortened >= NOTHING:
        return "little use"
    if share <= NEAR:
        return "near ours"
    return "longer" if shortened <= CLEARLY else "between"


def report(records: dict) -> dict[str, Any]:
    drawn = records["drawn"]
    rows = [r for r in drawn if r.get("eligible")]
    done = [r for r in rows if "refused" not in r]
    ds = [(r, d) for r in done for d in r["destinations"]]
    out: dict[str, Any] = {
        "library": records["library"],
        "fetched": len(drawn),
        "failed": sum("failed" in r for r in drawn),
        "eligible": len(rows),
        "translated": len(done),
        "destinations": len(ds),
        "refused": {
            "by reason": dict(Counter(r["refused"] for r in rows if "refused" in r)),
            "by size": {
                k: [sum("refused" in r for r in rows if a <= r["steps"] <= b),
                    sum(a <= r["steps"] <= b for r in rows)]
                for k, (a, b) in SIZES.items()
            },
        },
    }  # fmt: skip
    if not ds:
        return {**out, "reading": "refused"}
    listed = shares(done)
    flat = [v for one in listed for v in one]
    ratios = shares([{**r, "destinations": [d for d in r["destinations"] if d["wired"]]}
                     for r in done], over="wired")  # fmt: skip
    out["share"] = {
        "listed": once(listed),
        "wired": once(shares(done, "wired")),
        "led by the edges": once(shares(done, "leads")),
        "if conditions were held": once(shares(done, "if_held")),
        "each destination counted": median(flat),
        "least and most": [min(flat), max(flat)],
        "a quarter have at most": sorted(flat)[len(flat) // 4],
        "nothing to read": sum(v == 0 for v in flat),
    }
    out["of the wiring's list"] = {
        "median": once(ratios),
        "of the steps that the edges lead from": once(shares(done, over="leads")),
        "not shortened": sum(d["listed"] == d["wired"] for _, d in ds),
        "of": len(ds),
    }
    out["by size"] = {}
    for k, (a, b) in SIZES.items():
        some = shares(r for r in done if a <= r["steps"] <= b)
        out["by size"][k] = {"workflows": len(some), "listed": once(some) if some else None}
    causes: Counter = Counter()
    for _, d in ds:
        causes.update(d["causes"])
    out["what lists a step"] = dict(causes.most_common())
    coded = [(r, d) for r, d in ds if r["code"]]
    out["hand-written steps"] = {
        "workflows with any": sum(bool(r["code"]) for r in done),
        "of": len(done),
        "listed, of all, over destinations": [sum(d["code"] for _, d in coded),
                                              sum(r["code"] for r, _ in coded)],
    }  # fmt: skip
    out["led by the edges"] = {
        "translated": once([[n / r["steps"] for n in r["leads"]] for r in done]),
        "refused": once(gone) if (gone := [
            [n / r["steps"] for n in r["leads"]] for r in rows if "refused" in r]) else None,
    }  # fmt: skip
    out["belief"] = {
        name: {"before": _summary(belief([], p)), "after": _summary(belief(listed, p))}
        for name, p in PRIORS.items()
    }
    out["reading"] = reading(
        1 - len(done) / len(rows), out["share"]["listed"], out["of the wiring's list"]["median"]
    )
    return out

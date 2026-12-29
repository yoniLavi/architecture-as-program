"""The outcomes of the registration, from the records alone (D4, D6)."""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Iterable, Mapping
from fractions import Fraction
from statistics import median
from typing import Any

SIZES = {"8 to 12": (8, 12), "13 to 20": (13, 20), "21 or more": (21, 10**6)}
OURS = 0.50
NEAR, CLEARLY, NOTHING, REFUSED = 0.55, 0.85, 0.95, 0.5
READINGS = {
    "refused": "more than half were refused: no figure is claimed for the library",
    "little use": "contracts shorten almost nothing: the line holds, and is of little use here",
    "at most about ours": "no more has to be read than in ours, so ours is not a fact about our "
    "graphs alone",
    "longer": "more has to be read than in ours, and contracts still shorten the list clearly",
    "between": "more has to be read than in ours, and contracts shorten the list by little",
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
Shares = list[list[float]]


def shares(rows: Iterable[dict], key: str = "listed", over: str = "steps") -> Shares:
    """For each workflow, the share for each of its destinations that has one."""
    found = [[d[key] / (r["steps"] if over == "steps" else d[over])
              for d in r["destinations"] if d[key] is not None and (over == "steps" or d[over])]
             for r in rows if r.get("destinations")]  # fmt: skip
    return [one for one in found if one]


def _median(pairs: list, one: Any) -> float:
    """The value at which half the weight is reached, or the middle of two if it falls between."""
    pairs = sorted(pairs)
    half, so_far = sum((w for _, w in pairs), start=0 * one) / 2, 0 * one
    for i, (value, weight) in enumerate(pairs):
        so_far += weight
        if so_far == half:
            return (value + pairs[i + 1][0]) / 2
        if so_far > half:
            return value
    return pairs[-1][0]


def once(of: Shares) -> float | None:
    """The median over destinations, each workflow counting once however many it has."""
    if not of:
        return None
    return _median([(v, Fraction(1, len(one))) for one in of for v in one], Fraction(1))


def belief(of: Shares, prior: Mapping[str, Any], draws: int = 4000, seed: int = 7) -> list[float]:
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
        out.append(_median(pairs, 1.0))
    return sorted(out)


def summary(draws: list[float]) -> dict[str, float]:
    n = len(draws)
    return {
        "middle": round(draws[n // 2], 3),
        "from": round(draws[int(0.05 * n)], 3),
        "to": round(draws[int(0.95 * n)], 3),
        f"at most {NEAR}": round(sum(d <= NEAR for d in draws) / n, 3),
    }


def reading(refused: float, share: float, shortened: float) -> str:
    """The first of the readings that fits, fixed beforehand."""
    if refused > REFUSED:
        return "refused"
    if shortened >= NOTHING:
        return "little use"
    if share <= NEAR:
        return "at most about ours"
    return "longer" if shortened <= CLEARLY else "between"


def _figures(done: list[dict]) -> dict[str, float | None]:
    """Where there is no figure for held conditions, the list as it is stands in for it."""
    held = [{**r, "destinations": [{**d, "if_held": d["listed"]} if d["if_held"] is None else d
                                   for d in r["destinations"]]} for r in done]  # fmt: skip
    return {
        "listed": once(shares(done)),
        "by the edges alone": once(shares(done, "leads")),
        "with no contract": once(shares(done, "wired")),
        "if conditions were held": once(shares(held, "if_held")),
    }


def _tally(ds: list[dict], key: str) -> dict[str, int]:
    found: Counter = Counter()
    for d in ds:
        found.update(d[key])
    return dict(found.most_common())


def report(records: dict) -> dict[str, Any]:
    drawn = records["drawn"]
    rows = [r for r in drawn if "set aside" not in r]
    done = [r for r in rows if "refused" not in r]
    ds = [(r, d) for r in done for d in r["destinations"]]
    out: dict[str, Any] = {
        "library": records["library"],
        "drawn": len(drawn),
        "set aside": dict(Counter(r["set aside"] for r in drawn if "set aside" in r)),
        "eligible": len(rows),
        "translated": len(done),
        "destinations": len(ds),
        "with a step that names one on another way": sum(bool(r.get("apart")) for r in done),
        "refused": {
            "by reason": dict(Counter(r["refused"] for r in rows if "refused" in r)),
            "by size": {
                k: [
                    sum("refused" in r for r in rows if a <= r["steps"] <= b),
                    sum(a <= r["steps"] <= b for r in rows),
                ]
                for k, (a, b) in SIZES.items()
            },
        },
        "led by the edges": {
            "translated": once([[n / r["steps"] for n in r["leads"]] for r in done]),
            "refused": once([[n / r["steps"] for n in r["leads"]] for r in rows if "refused" in r]),
        },
    }
    if not ds:
        return {**out, "reading": "refused"}
    listed = shares(done)
    flat = sorted(v for one in listed for v in one)
    out["share"] = _figures(done)
    out["of single destinations"] = {
        "median": median(flat),
        "least and most": [flat[0], flat[-1]],
        "nothing to read": sum(v == 0 for v in flat),
        "without a figure for held conditions": sum(d["if_held"] is None for _, d in ds),
    }
    shortened = once(shares(done, over="wired"))
    out["what contracts are worth"] = {
        "of the list with no contract": shortened,
        "of the steps that edges lead from": once(shares(done, over="leads")),
        "not shortened": sum(d["listed"] == d["wired"] for _, d in ds),
        "as long as the edges' or longer": sum(d["listed"] >= d["leads"] for _, d in ds),
        "of": len(ds),
    }
    out["by size"] = {}
    for k, (a, b) in SIZES.items():
        some = [r for r in done if a <= r["steps"] <= b]
        out["by size"][k] = {"workflows": len(some), **_figures(some)}
    just = [d for _, d in ds]
    out["what is listed"] = {"kinds": _tally(just, "kinds"), "decides": _tally(just, "decides")}
    coded = [(r, d) for r, d in ds if r["code"]]
    out["hand-written steps"] = {
        "workflows with any": sum(bool(r["code"]) for r in done),
        "listed": sum(d["code"] for _, d in coded),
        "of": sum(r["code"] for r, _ in coded),
    }
    out["belief"] = {
        name: {"before": summary(belief([], p)), "after": summary(belief(listed, p))}
        for name, p in PRIORS.items()
    }
    out["reading"] = reading(1 - len(done) / len(rows), once(listed) or 0.0, shortened or 0.0)
    return out

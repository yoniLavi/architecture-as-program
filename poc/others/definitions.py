"""What n8n says of its own steps: every setting, what it is when it is left out, and when it
counts. An export leaves out a setting that has its default, so without this a setting that is not
there would be read as nothing.

    python -m poc.others.definitions      # from the two published packages → var/others/

Read from the packages that n8n publishes, at one fixed version. They are n8n's own, so what is
taken from them stays under `var/`, and the registration holds its hash."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import tarfile
import urllib.request
from functools import cache
from pathlib import Path
from typing import Any

AT = Path(__file__).resolve().parents[2] / "var" / "others" / "definitions.json"
PACKAGES = {
    "n8n-nodes-base": (
        "https://registry.npmjs.org/n8n-nodes-base/-/n8n-nodes-base-3.7.5.tgz",
        "aAZ/pb8/QwqaWIWtVjT004cUo5FEUVkkhzoH4gvs2oBPWeAghgGFXJUgTrrMZM/95UOGe0vIDwJtescI1SKfmg==",
    ),
    "@n8n/n8n-nodes-langchain": (
        "https://registry.npmjs.org/@n8n/n8n-nodes-langchain/-/n8n-nodes-langchain-3.7.5.tgz",
        "JYt1A8dvmsqO2Q0/PxwbdaTBeqhRcxGtiU8X+nLTUxAb3CxZRfP2hk7mZFf0A1DSo6IWLQvGHuJlTaoGc6PSWg==",
    ),
}
# A setting of which n8n says that it takes something from what comes in, though no expression in
# it says so.
USES = re.compile(
    r"\b(incoming|input) (data|items?|nodes?|fields?|propert\w+)\b|node receives|"
    r"\bbinary (data|fields?|propert\w+)|\b(propert\w+|fields?) (that|which) (holds?|contains?)|"
    r"\blist of (the )?([\w-]+ )?(properties|fields)\b|\bitem propert|\ball fields\b|"
    r"\bnode input names\b",
    re.I,
)


# Settings that name a file which comes in.
FILE = re.compile(
    r"binary|attachment|inputData|inputField|mediaPropertyName|dataPropertyName", re.I
)
NOTHING = (None, "", False, "none", "defineBelow", "*")  # said of a setting that takes nothing


def _setting(q: dict) -> dict:
    said = " ".join(str(q.get(k) or "") for k in ("displayName", "description", "hint"))
    return {
        "name": q["name"],
        "default": q.get("default"),
        "when": q.get("displayOptions") or {},
        # `output…` says where the answer is put.
        "uses": bool(USES.search(said)) and not q["name"].startswith("output"),
    }


def _uses(settings: list, found: set[str]) -> set[str]:
    """The names, at any depth, of the settings that take from what comes in."""
    for q in settings or []:
        if not isinstance(q, dict):
            continue
        if "type" in q and "name" in q and _setting(q)["uses"]:
            found.add(q["name"])
        _uses(q.get("values") or [], found)
        _uses(q.get("options") or [], found)
    return found


def _said(o: dict) -> str:
    return " ".join(str(o.get(k) or "") for k in ("name", "description"))


def _nested(settings: list, takes: dict[str, set], rows: dict[str, set]) -> None:
    """Choices of which n8n says that they take from what comes in, by the setting's name; and by
    the names of a group and of its rows, the settings of a row that take something when they are
    left out."""
    for q in settings or []:
        if not isinstance(q, dict):
            continue
        for o in q.get("options") or []:
            if not isinstance(o, dict):
                continue
            if "value" in o and USES.search(_said(o)):
                takes.setdefault(q["name"], set()).add(str(o["value"]))
            if "values" in o:
                left = {x["name"] for x in o["values"]
                        if isinstance(x.get("default"), str) and x["default"] not in NOTHING
                        and (FILE.search(x["name"]) or _setting(x)["uses"])}  # fmt: skip
                if left:
                    rows.setdefault(f"{q['name']}.{o['name']}", set()).update(left)
                _nested(o["values"], takes, rows)
        _nested([o for o in q.get("options") or [] if isinstance(o, dict) and "type" in o],
                takes, rows)  # fmt: skip


def distilled(package: str, nodes: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for n in nodes:
        takes: dict[str, set] = {}
        rows: dict[str, set] = {}
        _nested(n["properties"], takes, rows)
        versions = n["version"] if isinstance(n["version"], list) else [n["version"]]
        out.setdefault(f"{package}.{n['name'].rsplit('.', 1)[-1]}", []).append(
            {
                "versions": versions,
                "trigger": "trigger" in n["group"],
                "settings": [_setting(q) for q in n["properties"] if q["type"] != "notice"],
                "uses": sorted(_uses(n["properties"], set())),
                "takes": {k: sorted(v) for k, v in takes.items()},
                "rows": {k: sorted(v) for k, v in rows.items()},
            }
        )
    return out


@cache
def table() -> dict[str, list[dict]]:
    return json.loads(AT.read_text())


def digest() -> str:
    return hashlib.sha256(AT.read_bytes()).hexdigest()


def of(kind: str, version: float) -> dict | None:
    """What is said of a kind of step at one version, a tool's as the step's that it wraps. None
    for a kind that n8n does not publish."""
    found = table().get(kind) or table().get(re.sub(r"(Hitl)?Tool$", "", kind))
    if not found:
        return None
    exact = [d for d in found if version in d["versions"]]
    # A version that is gone, or is not there yet: the nearest one.
    return exact[0] if exact else min(
        found, key=lambda d: min(abs(v - version) for v in d["versions"])
    )  # fmt: skip


def _is(wanted: Any, value: Any) -> bool:
    if not (isinstance(wanted, dict) and "_cnd" in wanted):
        return wanted == value
    [(op, to)] = wanted["_cnd"].items()
    if op == "exists":
        return value not in (None, "")
    try:
        return {
            "eq": lambda: value == to,
            "not": lambda: value != to,
            "gte": lambda: value >= to,
            "lte": lambda: value <= to,
            "gt": lambda: value > to,
            "lt": lambda: value < to,
            "between": lambda: to["from"] <= value <= to["to"],
            "startsWith": lambda: str(value).startswith(to),
            "endsWith": lambda: str(value).endswith(to),
            "includes": lambda: to in str(value),
            "regex": lambda: bool(re.search(to, str(value))),
        }[op]()
    except (TypeError, KeyError):
        return False


def _counts(when: dict, params: dict, version: float) -> bool:
    """Whether a setting is there at all, given the others."""

    def meets(key: str, wanted: list) -> bool | None:
        if key == "@version":
            return any(_is(w, version) for w in wanted)
        if key.startswith("@"):
            return None
        value: Any = params
        for part in key.lstrip("/").split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if isinstance(value, dict) and "__rl" in value:
            value = value.get("value")
        values = value if isinstance(value, list) else [value]
        # A setting that is worked out may be any of them.
        if any(isinstance(v, str) and v.startswith("=") for v in values):
            return True
        return any(_is(w, v) for w in wanted for v in values)

    shown = [meets(k, w) for k, w in (when.get("show") or {}).items()]
    hidden = [meets(k, w) for k, w in (when.get("hide") or {}).items()]
    return False not in shown and True not in hidden


def filled(kind: str, version: float, params: dict) -> dict:
    """The settings with those that were left out, as n8n has them."""
    if (d := of(kind, version)) is None:
        return params
    out = dict(params)
    for _ in range(4):  # whether one counts may rest on another that was left out
        before = len(out)
        for q in d["settings"]:
            if q["name"] not in out and _counts(q["when"], out, version):
                out[q["name"]] = q["default"]
        if len(out) == before:
            break
    return out


def main() -> None:
    out: dict[str, list[dict]] = {}
    for package, (url, wanted) in PACKAGES.items():
        print(url, flush=True)
        with urllib.request.urlopen(url, timeout=120) as answer:
            data = answer.read()
        if hashlib.sha512(data).digest() != base64.b64decode(wanted):
            raise SystemExit(f"refused: {package} is not what it was")
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            nodes = json.load(tar.extractfile("package/dist/types/nodes.json"))  # type: ignore[arg-type]
        out |= distilled(package, nodes)
    AT.parent.mkdir(parents=True, exist_ok=True)
    AT.write_text(json.dumps(out, sort_keys=True))
    print(len(out), "kinds", digest())


if __name__ == "__main__":
    main()

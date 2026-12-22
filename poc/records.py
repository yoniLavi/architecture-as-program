"""Where the experiment's records live, and why one may be trusted (weave 8.1).

A record is written whole or not at all, and never rewritten. It carries the registration
it was made under, the `HEAD` it ran at, and a digest of itself. Reading one back checks
all three, so a record edited, planted, or left from before the registration is refused
and not counted. The digest catches an accident or a careless edit; it is no signature,
and someone set on forging a record could recompute it.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class RecordRefused(RuntimeError):
    """A record that is not one this run could have written."""


def digest(record: Mapping[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Store:
    """Records under one directory, all made under one `origin`."""

    root: Path
    origin: dict[str, str] = field(default_factory=dict)  # what every record must name

    def path(self, name: str) -> Path:
        return self.root / f"{name}.json"

    def get(self, name: str) -> dict | None:
        path = self.path(name)
        if not path.exists():
            return None
        try:
            record = json.loads(path.read_text())
        except ValueError as e:
            raise RecordRefused(f"{name}: not a record: {e}") from e
        if not isinstance(record, dict) or record.get("sha256") != digest(record):
            raise RecordRefused(f"{name}: its digest is not of what it holds")
        for key, want in self.origin.items():
            if record.get(key) != want:
                raise RecordRefused(f"{name}: made under another {key}")
        return record

    def put(self, name: str, record: Mapping[str, Any], **also: str) -> Path:
        made = {**record, **also, **self.origin}
        made["sha256"] = digest(made)
        path = self.path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        # ASCII, so any text a model sends can be written, a lone surrogate included.
        part.write_text(json.dumps(made, indent=1, sort_keys=True) + "\n")
        part.replace(path)
        return path

    def names(self, prefix: str) -> list[str]:
        base = self.root / prefix
        return sorted(f"{prefix}/{p.name.removesuffix('.json')}" for p in base.glob("*.json"))

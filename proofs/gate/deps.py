"""The source digest of every package a Lean project's manifest lists (the proof gate's,
weave 5.9). Stdlib only; run as `python3 -I deps.py <project>`.

One line per package, `<sha256>  <name>`, sorted by name. A package's digest is the
sha256 of the `shasum -a 256` style listing of its `.lean` sources, its lakefile, its
manifest and its toolchain file, by path relative to the package, sorted; its own
`.lake` directory is left out. The gate compares this with the project's pinned
`deps.sha256`: a dependency's sources (Aeneas's library defines the triple, `Vec` and
the scalars the statements use) are then as pinned. Its compiled files are not
checked: they are trusted as built from those sources (see proofs/README.md).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

KEPT = {"lakefile.lean", "lakefile.toml", "lake-manifest.json", "lean-toolchain"}


def digest(pkg: Path) -> str:
    lines = []
    for f in sorted(pkg.rglob("*"), key=lambda p: p.relative_to(pkg).as_posix()):
        rel = f.relative_to(pkg)
        if ".lake" in rel.parts or ".git" in rel.parts or not f.is_file():
            continue
        if f.suffix == ".lean" or f.name in KEPT:
            lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {rel.as_posix()}\n")
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def packages(project: Path) -> dict[str, Path]:
    manifest = json.loads((project / "lake-manifest.json").read_text())
    pkgs_dir = project / manifest.get("packagesDir", ".lake/packages")
    out = {}
    for p in manifest["packages"]:
        if p["type"] == "path":
            out[p["name"]] = (project / p["dir"]).resolve()
        else:
            out[p["name"]] = (pkgs_dir / p["name"] / (p.get("subDir") or "")).resolve()
    return out


def main(argv: list[str]) -> int:
    project = Path(argv[0]).resolve()
    for name, path in sorted(packages(project).items()):
        if not path.is_dir():
            print(f"missing  {name}")
            continue
        print(f"{digest(path)}  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

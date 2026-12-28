"""One start of the program like another (check-on-unseen-cases 1.1; design U6).

    steady("poc.change.unseen")     # first thing in `main`: starts the module again if need be

Customer support's audit step numbers its records with Python's `hash`, which differs with each
start of the program unless `PYTHONHASHSEED` is fixed. In entry 05's run the two versions on a page
were made in different starts, and so differed by a number that no alteration made. The step itself
is left alone, since closed work runs it."""

from __future__ import annotations

import os
import sys

SEED = "0"


def fixed() -> bool:
    return os.environ.get("PYTHONHASHSEED") == SEED and not sys.flags.hash_randomization


def steady(module: str) -> None:
    """Go on if this start is one like any other, and else begin again as one that is."""
    if not fixed():
        os.environ["PYTHONHASHSEED"] = SEED
        os.execv(sys.executable, [sys.executable, "-m", module, *sys.argv[1:]])


def held() -> None:
    """For a step that writes what is later set beside another start's."""
    if not fixed():
        raise RuntimeError(f"PYTHONHASHSEED is to be {SEED} here: call `steady` first")


if __name__ == "__main__":
    steady("poc.change.steady")
    held()
    print(hash("the same at each start"))

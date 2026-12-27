"""Free checks: small pure Python functions a model wrote, admitted and run apart
(measure-stated-contracts 1.3, design D8).

A check is one function of `inputs, params, sent, out, calls`. It returns True where the case
satisfies it, False where the case breaks it, and None where the case does not concern it.

`admit` parses the text and holds every node of its syntax tree to a fixed list: no import, no
loop without an end in sight (`while`), no attribute but a listed method called at once, no name
but the arguments, its own and a listed builtin. `run` evaluates admitted checks in a child
process with no inherited environment, a limit on each case and one on the whole.

**This is discipline and not a sandbox.** The list is short, but it is a list we wrote, over an
interpreter that was not built to be confined. The process limit catches what the list lets
through by mistake where that is time; nothing here would hold a determined attacker.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

ARGUMENTS = ("inputs", "params", "sent", "out", "calls")
BUILTINS = (
    "abs", "all", "any", "bool", "chr", "dict", "divmod", "enumerate", "filter", "float",
    "frozenset", "int", "isinstance", "len", "list", "map", "max", "min", "ord", "range",
    "repr", "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip",
)  # fmt: skip
METHODS = (
    "add", "append", "casefold", "count", "endswith", "extend", "find", "get", "index",
    "isalnum", "isalpha", "isdecimal", "isdigit", "islower", "isspace", "issubset",
    "issuperset", "isupper", "items", "join", "keys", "lower", "lstrip", "partition",
    "replace", "rfind", "rpartition", "rsplit", "rstrip", "split", "splitlines",
    "startswith", "strip", "title", "union", "upper", "values", "difference", "intersection",
)  # fmt: skip
_SYNTAX = (
    ast.arguments, ast.arg, ast.Return, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.For,
    ast.If, ast.Expr, ast.Pass, ast.Break, ast.Continue, ast.BoolOp, ast.BinOp, ast.UnaryOp,
    ast.Compare, ast.IfExp, ast.Call, ast.keyword, ast.ListComp, ast.SetComp, ast.DictComp,
    ast.GeneratorExp, ast.comprehension, ast.Subscript, ast.Slice, ast.Dict, ast.List,
    ast.Tuple, ast.Set, ast.JoinedStr, ast.FormattedValue, ast.Constant, ast.Name,
    ast.Starred, ast.Lambda, ast.NamedExpr, ast.Attribute, ast.boolop, ast.operator,
    ast.unaryop, ast.cmpop, ast.expr_context,
)  # fmt: skip
MAX_SOURCE = 4000
CASE_SECONDS, WHOLE_SECONDS = 1.0, 60.0

TRUE, FALSE, NOT_ASKED, RAISED, OVER = "true", "false", "not asked", "raised", "ran over"


class Refused(ValueError):
    """A check outside what is admitted, with what to say to its author."""


@dataclass(frozen=True)
class Check:
    name: str
    source: str


def split(text: str, most: int = MAX_SOURCE) -> list[Check]:
    """The checks in one block of Python, each admitted alone or refused."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        raise Refused(f"not Python: {e}") from e
    made = []
    for part in tree.body:
        if not isinstance(part, ast.FunctionDef):
            raise Refused(
                f"line {part.lineno}: only functions stand at the top, "
                f"`def name({', '.join(ARGUMENTS)}):`"
            )
        made.append(admit(ast.get_source_segment(text, part) or "", most))
    names = [c.name for c in made]
    if len(set(names)) != len(names):
        raise Refused("two checks have one name")
    return made


def admit(source: str, most: int = MAX_SOURCE, methods: Sequence[str] = METHODS) -> Check:
    """One function held to the list, or `Refused`."""
    if len(source) > most:
        raise Refused(f"a check is at most {most} characters")
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        raise Refused(f"not Python: {e}") from e
    if len(tree.body) != 1 or not isinstance(fn := tree.body[0], ast.FunctionDef):
        raise Refused("a check is one function")
    a = fn.args
    if (tuple(x.arg for x in a.args) != ARGUMENTS or a.vararg or a.kwarg or a.kwonlyargs
            or a.posonlyargs or a.defaults or fn.decorator_list):  # fmt: skip
        raise Refused(f"`{fn.name}` must be `def {fn.name}({', '.join(ARGUMENTS)}):`")
    if fn.name.startswith("_"):
        raise Refused(f"`{fn.name}`: a name does not start with an underscore")
    # Both are run when the function is defined, outside what is read below.
    if fn.returns or any(x.annotation for x in a.args) or getattr(fn, "type_params", None):
        raise Refused(f"`{fn.name}`: leave out type annotations")
    inside = [n for part in fn.body for n in ast.walk(part)]
    called = {id(n.func) for n in inside if isinstance(n, ast.Call)}
    own = {n.id for n in inside if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    own |= {x.arg for n in inside if isinstance(n, ast.Lambda) for x in ast.walk(n.args)
            if isinstance(x, ast.arg)}  # fmt: skip
    if taken := own & {*ARGUMENTS, *BUILTINS}:
        raise Refused(f"`{fn.name}` assigns to {sorted(taken)}; use another name")
    for n in inside:
        at = f"`{fn.name}`, line {getattr(n, 'lineno', '?')}"
        if not isinstance(n, _SYNTAX):
            raise Refused(f"{at}: {type(n).__name__} is not admitted")
        if isinstance(n, ast.Attribute) and (id(n) not in called or n.attr not in methods):
            raise Refused(f"{at}: `.{n.attr}` is not an admitted method call")
        if isinstance(n, ast.Name) and n.id not in {*ARGUMENTS, *BUILTINS, *own}:
            raise Refused(f"{at}: `{n.id}` is not admitted")
        if isinstance(n, ast.Name) and n.id.startswith("_") and n.id != "_":
            raise Refused(f"{at}: a name does not start with an underscore")
        if isinstance(n, ast.Call) and not (
            isinstance(n.func, ast.Attribute)
            or (isinstance(n.func, ast.Name) and n.func.id in BUILTINS)
        ):
            raise Refused(f"{at}: only a listed builtin or a listed method is called")
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
            raise Refused(f"{at}: `**` is not admitted")
    return Check(fn.name, source)


# The child: it reads the checks and the cases, and writes a line for each pair as it goes, so
# that a check which hangs past every limit loses its own answers and no other's.
_CHILD = r"""
import builtins, json, signal, sys
job = json.load(sys.stdin)
allowed = {n: getattr(builtins, n) for n in job["builtins"]}
class Over(BaseException): pass
def late(*_): raise Over()
# Time on the CPU, so that a stall of the machine is not charged to the check.
signal.signal(signal.SIGPROF, late)
space = {"__builtins__": allowed}
exec(compile(job["source"], "check", "exec"), space)
fn = space[job["name"]]
cases = [json.dumps(c) for c in job["cases"]]
write, flush = sys.stdout.write, sys.stdout.flush
for text in cases:
    case = json.loads(text)
    try:
        signal.setitimer(signal.ITIMER_PROF, job["seconds"])
        got = fn(*[case[a] for a in job["arguments"]])
        signal.setitimer(signal.ITIMER_PROF, 0)
        said = {True: "true", False: "false", None: "not asked"}[got] \
            if got is None or isinstance(got, bool) else "raised"
    except Over:
        said = "ran over"
    except BaseException:
        signal.setitimer(signal.ITIMER_PROF, 0)
        said = "raised"
    write(said + "\n"); flush()
"""


def run(
    check: Check, cases: Sequence[dict[str, Any]], whole: float = WHOLE_SECONDS,
    methods: Sequence[str] = METHODS,
) -> list[str]:  # fmt: skip
    """What the check says of each case. A case it never reached ran over."""
    if not cases:
        return []
    job = json.dumps({
        "source": admit(check.source, methods=methods).source, "name": check.name,
        "cases": list(cases), "builtins": BUILTINS, "arguments": ARGUMENTS, "seconds": CASE_SECONDS,
    })  # fmt: skip
    child = subprocess.Popen(
        [sys.executable, "-I", "-S", "-c", _CHILD],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, env={}, cwd="/",
    )  # fmt: skip
    try:
        text, _ = child.communicate(job, timeout=whole)
    except subprocess.TimeoutExpired:
        child.kill()
        text, _ = child.communicate()
    said = (text or "").splitlines()[: len(cases)]
    return said + [OVER] * (len(cases) - len(said))

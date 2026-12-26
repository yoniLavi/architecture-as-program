"""Validator for signal-graph JSON definitions.

Four layers of check:

  1. Structural. Required fields present with correct JSON types
     (informal mirror of graphs/schema.json).
  2. Intra-graph. Declared capabilities are used; declared boundary
     data inputs are consumed; edges reference existing nodes; sum-
     type variant ports exist; layout references only known nodes.
  3. Type-aware. Edge type compatibility with sum-type variant
     resolution, and trust propagation — every node that consumes an
     `Untrusted<_>` input and emits a non-`Untrusted` output must
     declare `discharges_trust: true`, making the discharge point
     explicit.
  4. Cross-graph. If a node's name matches another graph's `name`,
     its input list must equal that graph's parameter list. Catches
     sub-graph signature mismatches.

Designed to be stdlib-only so the pre-commit hook stays portable.
The validator is imported by tests and wrapped by
scripts/validate-graphs.py for CLI use.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from pathlib import Path

import contract_composition
import graph_obligations
from type_parser import (
    BUDGET_KINDS,
    BUDGETS,
    CAPABILITY_HEADS,
    NEVER_GRANTED,
    TARGET_KINDS,
    ParseError,
    TApp,
    TList,
    TName,
    Trust,
    TSum,
    Type,
    contains_capability,
    deep_trust_level,
    drive_ops,
    is_assignable,
    output_variant_levels,
    parse_type,
    payments_scope,
    profile_fields,
    recipient_scope,
    scheduled_scope,
    split_budgets,
    strip_trust,
    sum_roles,
    sum_variant_type,
    target_scope,
    trust_flows_to,
    trust_level,
    trust_meet,
    unparse,
    write_operations,
)

_NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")


# ── Per-graph validation ───────────────────────────────────────────


def _validate_structure(graph: dict, path: Path, errors: list[str]) -> bool:
    """Minimal structural check. Returns True if the graph is valid
    enough to proceed to semantic checks."""
    ok = True
    for field in ("name", "parameters", "capabilities", "nodes", "data_edges"):
        if field not in graph:
            errors.append(f"{path.name}: missing required field: {field}")
            ok = False
    if not ok:
        return False

    if not isinstance(graph["name"], str) or not _NAME_RE.match(graph["name"]):
        errors.append(f"{path.name}: `name` must be PascalCase, got: {graph['name']!r}")
        ok = False
    for f in ("parameters", "capabilities"):
        v = graph[f]
        if not isinstance(v, list) or not all(isinstance(s, str) and s for s in v):
            errors.append(f"{path.name}: `{f}` must be a list of non-empty strings")
            ok = False
    if not isinstance(graph["nodes"], list) or not graph["nodes"]:
        errors.append(f"{path.name}: `nodes` must be a non-empty list")
        ok = False
    if not isinstance(graph["data_edges"], list):
        errors.append(f"{path.name}: `data_edges` must be a list")
        ok = False
    if "obligations" in graph and (error := _obligations_shape_error(graph["obligations"])):
        errors.append(f"{path.name}: `obligations` {error}")
        ok = False
    return ok


def _obligations_shape_error(block: object) -> str | None:
    """Why an `obligations` block is not one, or None (mirrors graphs/schema.json). What the
    block asks is checked by `_validate_obligations`."""
    if not isinstance(block, dict) or not set(block) <= {"outside", "properties"}:
        return "must hold `outside`, and may hold `properties`, and nothing else"
    outside = block.get("outside")
    if not isinstance(outside, dict) or not all(isinstance(v, bool) for v in outside.values()):
        return "must say in `outside`, of each data input, true or false"
    properties = block.get("properties", [])
    if not isinstance(properties, list):
        return "must hold `properties` as a list"
    for p in properties:
        kinds = [{"node", "after"}, {"node", "guaranteed"}]
        if (
            not isinstance(p, dict)
            or set(p) not in kinds
            or not all(isinstance(v, str) and v for v in p.values())
        ):
            return f"holds {p!r}, which is neither {{node, after}} nor {{node, guaranteed}}"
    return None


def _head(ast: Type) -> str | None:
    """The kind a capability type names: its head, or its bare name (`Clock`)."""
    if isinstance(ast, TApp):
        return ast.head
    if isinstance(ast, TName):
        return ast.name
    return None


def _readable(ast: Type) -> Type:
    return ast


# The banking kinds narrow on arguments, so their scopes must parse. (The older
# kinds' shapes are checked where they are provisioned.)
_BANKING_SCOPES = {
    "Payments": payments_scope,
    "ScheduledPayments": scheduled_scope,
    "UserProfile": profile_fields,
    # The workspace kinds (add-paper-5 D6), under the same rule.
    "Email": recipient_scope,
    "Calendar": recipient_scope,
    "FileShare": recipient_scope,
    "DriveWrite": drive_ops,
    # The travel and Slack kinds (second-coverage-run 1.2), under the same rule.
    **dict.fromkeys(TARGET_KINDS, target_scope),
}


def _data_inputs(node: dict, caps: list[str]) -> list[str]:
    """Non-capability inputs of a node, in declaration order."""
    return [inp for inp in node["inputs"] if inp not in caps]


def _try_parse(src: str, label: str, path: Path, errors: list[str]) -> Type | None:
    try:
        return parse_type(src)
    except ParseError as e:
        errors.append(f"{path.name}: cannot parse {label}: {e}")
        return None


# A node's store budget (weave B3.1): fuel in operators, memory in bytes, a deadline
# in milliseconds, each a positive whole number, at least one given. Enforced only
# on the confined tier; the runtime refuses a budgeted node on the host tier.
BUDGET_KEYS = frozenset({"fuel", "memory_bytes", "deadline_ms"})


_BUDGET_KINDS_TEXT = "; ".join(f"{k}: {', '.join(sorted(v))}" for k, v in sorted(BUDGETS.items()))


def _malformed_budget(text: str) -> bool:
    """`text` parses and carries a budget, but not a well-formed one."""
    try:
        t = parse_type(text)
    except ParseError:
        return False  # the parse error is reported where every input is parsed
    return _has_budget(t) and split_budgets(t) is None


def _has_budget(t: Type) -> bool:
    if isinstance(t, TApp):
        return t.head in BUDGET_KINDS or any(_has_budget(a) for a in t.args)
    return False


def _sent_fields(node: dict) -> list[str]:
    """Every field of `sent` a node's `ensures` names ("" for `sent` itself): in the
    relational atom, bare or guarded, or as the list an `each` ranges over."""
    ensures = node.get("ensures")
    if not isinstance(ensures, list):
        return []
    found: list[str] = []
    for c in ensures:
        if isinstance(c, str):
            text = _CONTRACT_QUOTED.sub("''", c.strip())
            if m := _CONTRACT_WHEN.match(text):
                text = m.group(2)  # a variant may be called `sent`
            found += [m.group(1) or "" for m in _CONTRACT_SENT.finditer(text)]
    return found


def _input_positions(node: dict) -> list[int]:
    """Every position `inN` a relational, guarded or element contract reads."""
    found: list[int] = []
    for key in ("requires", "ensures"):
        clauses = node.get(key)
        for c in clauses if isinstance(clauses, list) else ():
            text = _CONTRACT_QUOTED.sub("''", c.strip()) if isinstance(c, str) else ""
            if m := _CONTRACT_WHEN.match(text):
                text = m.group(2)
            if _CONTRACT_REL.match(text) or _CONTRACT_EACH.match(text):
                found += [int(i) for i in re.findall(r"(?<![\w.])in(\d+)(?![\w])", text)]
    return found


def _budget_shape_error(budget: object) -> str | None:
    if not isinstance(budget, dict) or not budget:
        return "must be a non-empty object"
    extra = set(budget) - BUDGET_KEYS
    if extra:
        return f"has unknown keys {sorted(extra)}; it takes {sorted(BUDGET_KEYS)}"
    for k, v in budget.items():
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            return f"`{k}` must be a positive integer, not {v!r}"
    return None


def _validate_semantic(graph: dict, path: Path, errors: list[str]) -> dict[str, dict]:
    params = graph["parameters"]
    caps = graph["capabilities"]
    nodes = graph["nodes"]
    edges = graph["data_edges"]

    # Every capability must be declared as a parameter.
    for c in caps:
        if c not in params:
            errors.append(f"{path.name}: capability {c!r} not listed in parameters")

    # Nodes: shape + uniqueness.
    node_map: dict[str, dict] = {}
    for n in nodes:
        if not isinstance(n, dict):
            errors.append(f"{path.name}: node must be an object, got: {n!r}")
            continue
        missing = [f for f in ("name", "inputs", "output") if f not in n]
        if missing:
            errors.append(f"{path.name}: node missing fields {missing}: {n}")
            continue
        nname = n["name"]
        if not isinstance(nname, str) or not _NAME_RE.match(nname):
            errors.append(f"{path.name}: node name must be PascalCase: {nname!r}")
            continue
        if nname in node_map:
            errors.append(f"{path.name}: duplicate node name: {nname!r}")
            continue
        if not isinstance(n["inputs"], list) or not all(
            isinstance(s, str) and s for s in n["inputs"]
        ):
            errors.append(
                f"{path.name}: node {nname!r} `inputs` must be a list of non-empty strings"
            )
            continue
        if not isinstance(n["output"], str) or not n["output"]:
            errors.append(f"{path.name}: node {nname!r} `output` must be a non-empty string")
            continue
        if "discharges_trust" in n and not isinstance(n["discharges_trust"], bool):
            errors.append(f"{path.name}: node {nname!r} `discharges_trust` must be boolean")
            continue
        if "binds_principal" in n and not isinstance(n["binds_principal"], bool):
            errors.append(f"{path.name}: node {nname!r} `binds_principal` must be boolean")
            continue
        if "each" in n and not isinstance(n["each"], bool):
            errors.append(f"{path.name}: node {nname!r} `each` must be boolean")
            continue
        if "merge" in n and not isinstance(n["merge"], bool):
            errors.append(f"{path.name}: node {nname!r} `merge` must be boolean")
            continue
        malformed = [t for t in n["inputs"] if _malformed_budget(t)]
        if malformed:
            errors.append(
                f"{path.name}: node {nname!r} has a malformed budget in {malformed}: a budget "
                f"trails its kind's own scope, once per kind, as a whole number, and only on "
                f"a kind that takes it ({_BUDGET_KINDS_TEXT})"
            )
            continue
        sent, writes = _sent_fields(n), [write_operations(t) for t in n["inputs"]]
        if sent and not any(writes):
            errors.append(
                f"{path.name}: node {nname!r} states `sent` in its ensures but holds no "
                f"grant that writes, so the atom would hold of no write"
            )
            continue
        declared = {f for ops in writes for fields in ops.values() for f in fields}
        if unknown := sorted({f for f in sent if f} - declared):
            errors.append(
                f"{path.name}: node {nname!r} states `sent.{unknown[0]}` in its ensures, and no "
                f"write its grants declare has that argument, so the atom would hold of no write"
            )
            continue
        n_data = sum(t not in graph["capabilities"] for t in n["inputs"])
        beyond = sorted({i for i in _input_positions(n) if i >= n_data})
        if beyond:
            errors.append(
                f"{path.name}: node {nname!r} has a contract that names in{beyond[0]}, but the "
                f"node has {n_data} data input(s)"
            )
            continue
        budget_error = _budget_shape_error(n.get("budget"))
        if "budget" in n and budget_error:
            errors.append(f"{path.name}: node {nname!r} `budget` {budget_error}")
            continue
        # Contracts are checked for *parseability* here. Resolvable field paths are
        # not yet checked anywhere before a run (poc/contracts.py
        # `unresolvable_paths` is not called). The split is forced by what each
        # layer can know: this
        # validator is dependency-free and holds no field schema for a declared type
        # name, so it can tell a malformed predicate from a well-formed one but not
        # a real field from an imagined one.
        contract_error = _contract_syntax_error(n, caps)
        if contract_error is not None:
            # Record it and keep the node: dropping it would cascade into
            # spurious "unknown node" errors on every edge that names it, and
            # silently skip the node's other checks.
            errors.append(f"{path.name}: node {nname!r} {contract_error}")
        node_map[nname] = n

    # Capabilities are provisioned through `with` clauses and never carried as
    # data. A capability type in a data position — a boundary parameter not
    # declared as a capability, a data input, or anywhere in an output — would be
    # a handle passed along an edge: the reference passing the graph gives up to
    # keep its authority topology statically analysable. A spelling variant of a
    # declared capability lands here too, rather than silently becoming data.
    for c in caps:
        ast = _try_parse(c, f"capability {c!r}", path, errors)
        if ast is not None and not (
            (isinstance(ast, TApp) and ast.head in CAPABILITY_HEADS)
            or (isinstance(ast, TName) and ast.name in CAPABILITY_HEADS)
        ):
            errors.append(f"{path.name}: {c!r} is listed as a capability but is not one")
        elif ast is not None and _head(ast) in NEVER_GRANTED:
            errors.append(
                f"{path.name}: grants {c!r}, a capability kind no graph may hold; "
                f"a task that needs it is outside what a graph is granted"
            )
        elif ast is not None and _BANKING_SCOPES.get(_head(ast) or "", _readable)(ast) is None:
            # A scope no narrowing rule can read would be refused at provisioning;
            # refusing it here says why, before anything runs.
            errors.append(f"{path.name}: capability {c!r} has a scope this kind cannot read")
    for p in params:
        if p in caps:
            continue
        ast = _try_parse(p, f"parameter {p!r}", path, errors)
        if ast is not None and contains_capability(ast):
            errors.append(
                f"{path.name}: parameter {p!r} carries a capability type as data; "
                f"capabilities are provisioned, not passed along edges"
            )
    for nname, n in node_map.items():
        positions = [("input", i) for i in n["inputs"] if i not in caps]
        positions.append(("output", n["output"]))
        for role, src in positions:
            ast = _try_parse(src, f"{role} of node {nname!r}", path, errors)
            if ast is not None and contains_capability(ast):
                errors.append(
                    f"{path.name}: node {nname!r} has a capability type in a data "
                    f"{role} ({src!r}); capabilities are provisioned through `with` "
                    f"clauses, not passed along edges"
                )

    # A principal binder must hold authority to scope. Declaring the acting-on-
    # behalf-of hop on a node that holds no capability is a marker with nothing to
    # bind — the same class of error as declaring a trust discharge on a node with
    # no untrusted input, and caught here for the same reason: a declaration that
    # cannot mean anything is a graph mistake, not a runtime surprise.
    for nname, n in node_map.items():
        if not n.get("binds_principal", False):
            continue
        if not any(inp in caps for inp in n["inputs"]):
            errors.append(
                f"{path.name}: node {nname!r} declares `binds_principal: true` but holds no "
                f"capability; a principal binder with no authority to scope binds nothing"
            )

    # Every declared capability must be used by at least one node.
    used_caps: set[str] = set()
    for n in node_map.values():
        for inp in n["inputs"]:
            if inp in caps:
                used_caps.add(inp)
    for c in caps:
        if c not in used_caps:
            errors.append(f"{path.name}: capability {c!r} declared but never used in any node")

    # Every non-capability parameter must be consumed by at least one node.
    data_params = [p for p in params if p not in caps]
    consumed: set[str] = set()
    for n in node_map.values():
        for inp in n["inputs"]:
            if inp in data_params:
                consumed.add(inp)
    for p in data_params:
        if p not in consumed:
            errors.append(f"{path.name}: boundary data input {p!r} declared but never consumed")

    _validate_edges(path, node_map, caps, edges, errors)
    _validate_each_shape(path, node_map, caps, errors)
    _validate_entry(path, node_map, data_params, caps, edges, errors)
    _validate_node_trust_flow(path, node_map, caps, errors)
    _validate_binds(path, node_map, caps, errors)
    _validate_identities(path, node_map, caps, errors)
    _validate_layout(path, node_map, graph.get("layout", {}), errors)

    return node_map


def _list_element(src: str) -> Type | None:
    """`T` if `src` is `List<T>`, else None."""
    try:
        ast = parse_type(src)
    except ParseError:
        return None
    if isinstance(ast, TApp) and ast.head == "List" and len(ast.args) == 1:
        return ast.args[0]
    return None


def _validate_each_shape(
    path: Path,
    node_map: dict[str, dict],
    caps: list[str],
    errors: list[str],
) -> None:
    """The per-item map, intra-graph half. A node declaring `"each": true` is
    applied to each element of a list, so it takes exactly one data input, a
    `List<_>`, and emits a `List<_>`. Whether the element types are the referenced
    graph's boundary types is the cross-graph half (`_validate_cross_graph`); this
    half is what can be said of the node alone, and it is said here so that a
    malformed map is rejected even when the graph it names is not in the batch."""
    for name, n in node_map.items():
        if not n.get("each", False):
            continue
        if "budget" in n:
            errors.append(
                f"{path.name}: per-item node {name!r} declares a budget; a store budget "
                f"bounds one confined body, and a per-item node is a sub-graph"
            )
        data = _data_inputs(n, caps)
        if len(data) != 1 or _list_element(data[0]) is None:
            errors.append(
                f"{path.name}: per-item node {name!r} must take exactly one data input, "
                f"a `List<_>` (it takes {data}); `each` applies a sub-graph to each element"
            )
        if _list_element(n["output"]) is None:
            errors.append(
                f"{path.name}: per-item node {name!r} must emit a `List<_>` "
                f"(it emits {n['output']!r}); one output element per input element"
            )


def _validate_capability_identities_shape(
    path: Path, name: str, ci: object, errors: list[str]
) -> dict | None:
    """Shape-only check for a node's optional `capability_identities` field:
    it must be an object mapping capability-type strings to non-empty label
    strings. Returns the map if well-shaped, else None (with errors appended).
    Kept separate from the semantic check so a malformed field fails loudly
    rather than being silently ignored."""
    if not isinstance(ci, dict):
        errors.append(
            f"{path.name}: node {name!r} `capability_identities` must be an object "
            f"mapping a capability type to an identity label"
        )
        return None
    ok = True
    for cap_type, label in ci.items():
        if not isinstance(label, str) or not label:
            errors.append(
                f"{path.name}: node {name!r} identity label for {cap_type!r} must be "
                f"a non-empty string"
            )
            ok = False
    return ci if ok else None


def _validate_identities(
    path: Path,
    node_map: dict[str, dict],
    caps: list[str],
    errors: list[str],
) -> None:
    """Validate optional per-node `capability_identities` declarations.

    An identity labels a distinct instance of a capability the node holds, so the
    sole semantic rule — the *same* one the runtime enforces at assembly time (see
    `poc/graph.py`) — is that the labelled type is actually a capability the node
    declares in its `inputs`. Catching it here means a misrouted identity is a
    validation error, mirroring the runtime's assembly-time rejection, rather than
    surfacing only when someone tries to assemble the graph."""
    cap_set = set(caps)
    for name, n in node_map.items():
        if "capability_identities" not in n:
            continue
        ci = _validate_capability_identities_shape(path, name, n["capability_identities"], errors)
        if ci is None:
            continue
        for cap_type in ci:
            if cap_type not in cap_set:
                errors.append(
                    f"{path.name}: node {name!r} declares an identity for {cap_type!r}, "
                    f"which is not a declared capability of the graph"
                )
            elif cap_type not in n["inputs"]:
                errors.append(
                    f"{path.name}: node {name!r} declares an identity for capability "
                    f"{cap_type!r} it does not hold; an identity may be declared only for "
                    f"a capability the node's `inputs` names"
                )


def _validate_entry(
    path: Path,
    node_map: dict[str, dict],
    data_params: list[str],
    caps: list[str],
    edges: list[dict],
    errors: list[str],
) -> None:
    """A graph runs from one entry: the only node no data edge reaches, taking the
    boundary input. The runtime once took the first node in file order whose input
    matched the boundary type, so a validated `T → T` gate (an audit step, a filter)
    listed after the node it guards was skipped silently, and a node no edge reached
    validated and never ran (round K, 30 September 2026). With one entry and no
    cycle, every node is reachable from it."""
    targets = {e["to"] for e in edges if isinstance(e, dict) and "to" in e}
    entries = sorted(n for n in node_map if n not in targets)
    if len(entries) != 1:
        errors.append(
            f"{path.name}: {len(entries)} nodes are reached by no edge ({entries}); a graph "
            f"runs from exactly one entry node, so any other would never run"
        )
        return
    if len(data_params) != 1:
        errors.append(
            f"{path.name}: a graph takes exactly one boundary data input, got {data_params}"
        )
        return
    # The entry's data input is the boundary and nothing else: a second data input
    # would have no edge and no boundary to supply it, and the node would run with it
    # unsatisfied. Its other inputs must be the graph's declared capabilities.
    entry_data = [i for i in node_map[entries[0]]["inputs"] if i not in caps]
    if entry_data != data_params:
        errors.append(
            f"{path.name}: entry node {entries[0]!r} does not take the boundary input "
            f"{data_params[0]!r} as its only data input (it takes {entry_data})"
        )


def _validate_edges(
    path: Path,
    node_map: dict[str, dict],
    caps: list[str],
    edges: list[dict],
    errors: list[str],
) -> None:
    # Track, per source node, which output-variant roles have at least one
    # consumer. Used for the variant-completeness check below.
    consumed_ports: dict[str, set[str]] = {n: set() for n in node_map}
    seen_edges: set[tuple[str, str, object]] = set()
    successors: dict[str, set[str]] = {n: set() for n in node_map}
    # target node → input position → the `from` of every edge feeding it, and the
    # same edges as (source node, port, position), for the join checks below.
    fed: dict[str, dict[int, list[str]]] = {n: {} for n in node_map}
    in_edges: dict[str, list[tuple[str, str | None, int]]] = {n: [] for n in node_map}

    for e in edges:
        if not isinstance(e, dict) or "from" not in e or "to" not in e:
            errors.append(f"{path.name}: edge must be an object with `from` and `to`: {e!r}")
            continue
        fr = e["from"]
        to = e["to"]
        # The runtime schedules a node once per arriving edge, so a repeated
        # edge runs its target twice (a tool-capable node twice, a reply sent
        # twice) — fan-out the model does not address. Two edges from one source
        # into *different* positions of a join are different edges.
        if (fr, to, e.get("to_input")) in seen_edges:
            errors.append(f"{path.name}: duplicate edge {fr!r}→{to!r}")
            continue
        seen_edges.add((fr, to, e.get("to_input")))
        base = fr.rsplit(".", 1)[0] if "." in fr else fr
        if base in successors and to in node_map:
            successors[base].add(to)
        if "." in fr:
            from_node, port = fr.rsplit(".", 1)
        else:
            from_node, port = fr, None

        if from_node not in node_map:
            errors.append(f"{path.name}: edge `from` references unknown node: {fr!r}")
            continue
        if to not in node_map:
            errors.append(f"{path.name}: edge `to` references unknown node: {to!r}")
            continue

        src_node = node_map[from_node]
        tgt_node = node_map[to]

        src_output_ast = _try_parse(
            src_node["output"], f"output of node {from_node!r}", path, errors
        )
        if src_output_ast is None:
            continue

        # Variant resolution.
        if port is not None:
            variants = sum_roles(src_output_ast)
            if not variants:
                errors.append(
                    f"{path.name}: edge {fr!r}→{to!r} addresses a port but "
                    f"{from_node!r}'s output is not a sum type: "
                    f"{unparse(src_output_ast)!r}"
                )
                continue
            if port not in variants:
                errors.append(
                    f"{path.name}: edge {fr!r}→{to!r} addresses unknown port "
                    f"{port!r}; available variants: {variants}"
                )
                continue
            src_ast = sum_variant_type(src_output_ast, port)
            if src_ast is None:
                continue  # shouldn't happen given the check above
            consumed_ports[from_node].add(port)
        else:
            if sum_roles(src_output_ast):
                # The runtime routes a labelled sum's variant by its role, so an
                # unported edge from one never fires: it would read as consuming
                # every variant while carrying none, and a branch it "covers"
                # would be dropped silently at run time.
                errors.append(
                    f"{path.name}: edge {fr!r}→{to!r}: {from_node!r} emits a labelled "
                    f"sum, which is consumed by port; the runtime routes a variant by "
                    f"its role, so a whole-output edge never fires"
                )
                continue
            src_ast = src_output_ast

        # Target data-input resolution.
        tgt_data = _data_inputs(tgt_node, caps)
        if len(tgt_data) == 0:
            errors.append(f"{path.name}: edge {fr!r}→{to!r}: target node {to!r} has no data inputs")
            continue
        # Which of the target's data inputs this edge feeds. A node with one data
        # input needs no position; a node with several is a *join*, and each edge
        # into it names the position it fills, so that values are delivered by
        # position and never by the order they happened to arrive in.
        position = e.get("to_input")
        if position is None:
            if len(tgt_data) > 1:
                errors.append(
                    f"{path.name}: edge {fr!r}→{to!r}: target node {to!r} joins "
                    f"{len(tgt_data)} data inputs ({tgt_data}), so each edge into it "
                    f"must name its join position (`to_input`)"
                )
                continue
            position = 0
        elif (
            not isinstance(position, int)
            or isinstance(position, bool)
            or not 0 <= position < len(tgt_data)
        ):
            errors.append(
                f"{path.name}: edge {fr!r}→{to!r} names join position {position!r}, "
                f"but {to!r} has {len(tgt_data)} data input(s)"
            )
            continue
        fed[to].setdefault(position, []).append(fr)
        in_edges[to].append((from_node, port, position))

        tgt_ast = _try_parse(tgt_data[position], f"input of node {to!r}", path, errors)
        if tgt_ast is None:
            continue

        # Two independent obligations, kept apart on purpose. (1) Data
        # compatibility: the carried shapes, with any trust wrapper
        # stripped, must match. (2) Trust flow: the source's trust label
        # must flow to the target's under the lattice — no upward
        # coercion. Folding trust into the edge check this way is what
        # makes trust laundering a wiring error rather than a separate
        # side-condition (see _validate_node_trust_flow for the node-body
        # half of the same discipline).
        if strip_trust(src_ast) != strip_trust(tgt_ast):
            errors.append(
                f"{path.name}: edge {fr!r}→{to!r}: type mismatch.\n"
                f"      source emits: {unparse(src_ast)}\n"
                f"      target wants: {unparse(tgt_ast)}"
            )
        elif not trust_flows_to(trust_level(src_ast), trust_level(tgt_ast)):
            errors.append(
                f"{path.name}: edge {fr!r}→{to!r}: trust-lattice violation "
                f"(upward coercion).\n"
                f"      source emits: {unparse(src_ast)} (untrusted)\n"
                f"      target wants: {unparse(tgt_ast)} (trusted)\n"
                f"      `Untrusted<_>` does not flow to a clean requirement; "
                f"route it through a declared discharger first."
            )

    # The graphs run a single active path from boundary to terminal; a cycle
    # would run without bound (a reply node wired back to the entry sends a
    # reply per lap). Reject it rather than leave the runtime to loop.
    def _on_cycle(start: str) -> bool:
        stack, visited = [start], set()
        while stack:
            for nxt in successors.get(stack.pop(), ()):
                if nxt == start:
                    return True
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        return False

    cyclic = sorted(n for n in successors if _on_cycle(n))
    if cyclic:
        errors.append(
            f"{path.name}: the data edges form a cycle through {cyclic}; a signal graph is acyclic"
        )

    _validate_joins(path, node_map, caps, fed, in_edges, errors)

    # Variant-completeness sweep: for every labelled sum output, every
    # declared variant must have at least one consuming edge on its own
    # port. (A whole-output edge from a labelled sum is rejected above: the
    # runtime never sends a variant along one, so it covers nothing.)
    for name, n in node_map.items():
        output_ast = _try_parse(n["output"], f"output of node {name!r}", path, errors)
        if output_ast is None:
            continue
        variants = sum_roles(output_ast)
        if not variants:
            continue
        unconsumed = [v for v in variants if v not in consumed_ports[name]]
        for role in unconsumed:
            errors.append(
                f"{path.name}: node {name!r} declares output variant "
                f"{role!r} but no edge consumes it; the variant is dead "
                f"code at the graph level."
            )


def _validate_joins(
    path: Path,
    node_map: dict[str, dict],
    caps: list[str],
    fed: dict[str, dict[int, list[str]]],
    in_edges: dict[str, list[tuple[str, str | None, int]]],
    errors: list[str],
) -> None:
    """The positional join: a node with several data inputs, run once, when every
    position holds a value.

    Two rules. (1) Each position is fed by exactly one edge. A position with none
    would wait for ever; a position with two would be a *merge* of streams, whose
    result depends on which arrived first — the order-sensitive case this design
    deliberately leaves open. (2) The positions must not lie on mutually exclusive
    branches of one sum: a node emits one variant per run, so a join fed from two
    of its variants could never fire.

    What is not checked here: a join one of whose positions is conditional and
    another not. It fires on some runs and is left waiting on others, and the
    runtime refuses a run that ends that way rather than dropping the value.

    One relaxation, opt-in: a node declaring `merge: true` may take several edges at
    one position, provided every pair of them is *exclusive* — each lies on a
    different variant of one sum, so at most one can fire in a run. Exactly one
    value then arrives, and no arrival order needs recording: the order-insensitive
    case of a merge. The runtime already refuses a second arrival, so a merge the
    validator could not prove exclusive is rejected here rather than at run time."""
    joins = {name: n for name, n in node_map.items() if len(_data_inputs(n, caps)) > 1}
    merges = {name for name, n in node_map.items() if n.get("merge", False) is True}
    for name, n in joins.items():
        data = _data_inputs(n, caps)
        for position in range(len(data)):
            sources = fed[name].get(position, [])
            if name in merges and len(sources) > 1:
                continue  # checked for exclusivity below
            if len(sources) != 1:
                errors.append(
                    f"{path.name}: join position {position} of node {name!r} "
                    f"({data[position]}) is fed by {len(sources)} edges"
                    f"{' (' + ', '.join(sources) + ')' if sources else ''}; each position "
                    f"of a join takes exactly one"
                )

    # The branch conditions a node's running depends on: the (sum node, role)
    # pairs that must all have been emitted for a value to reach it. Positions
    # combine by union (all are needed); several edges into one position are
    # alternatives, so only what they share is certain.
    memo: dict[str, frozenset[tuple[str, str]]] = {}

    def conditions(node: str, visiting: frozenset[str]) -> frozenset[tuple[str, str]]:
        if node in memo:
            return memo[node]
        if node in visiting:  # a cycle, reported elsewhere
            return frozenset()
        by_position: dict[int, list[frozenset[tuple[str, str]]]] = {}
        for src, port, position in in_edges[node]:
            cond = conditions(src, visiting | {node})
            if port is not None:
                cond = cond | {(src, port)}
            by_position.setdefault(position, []).append(cond)
        result: frozenset[tuple[str, str]] = frozenset()
        for alternatives in by_position.values():
            result |= frozenset.intersection(*alternatives)
        memo[node] = result
        return result

    for name in sorted(merges):
        n = node_map[name]
        if "merge" in n and not isinstance(n["merge"], bool):
            continue
        by_position: dict[int, list[tuple[str, str | None]]] = {}
        for src, port, position in in_edges[name]:
            by_position.setdefault(position, []).append((src, port))
        if not any(len(edges) > 1 for edges in by_position.values()):
            errors.append(
                f"{path.name}: node {name!r} declares `merge: true` but no input of it is "
                f"fed by more than one edge; a merge with one source merges nothing"
            )
            continue
        for position, edges in sorted(by_position.items()):
            conds = [
                (
                    f"{src}{'.' + port if port else ''}",
                    conditions(src, frozenset())
                    | ({(src, port)} if port is not None else frozenset()),
                )
                for src, port in edges
            ]
            for i, (a_label, a) in enumerate(conds):
                for b_label, b in conds[i + 1 :]:
                    a_roles: dict[str, set[str]] = {}
                    for sum_node, role in a:
                        a_roles.setdefault(sum_node, set()).add(role)
                    if not any(
                        sum_node in a_roles and role not in a_roles[sum_node]
                        for sum_node, role in b
                    ):
                        errors.append(
                            f"{path.name}: merge {name!r} position {position} is fed by "
                            f"{a_label} and {b_label}, which are not exclusive branches of "
                            f"one sum; both could arrive, and a merge takes exactly one value"
                        )

    for name in joins:
        roles_by_sum: dict[str, set[str]] = {}
        for sum_node, role in conditions(name, frozenset()):
            roles_by_sum.setdefault(sum_node, set()).add(role)
        for sum_node, roles in sorted(roles_by_sum.items()):
            if len(roles) > 1:
                errors.append(
                    f"{path.name}: join {name!r} takes inputs from mutually exclusive "
                    f"branches of {sum_node!r} ({sorted(roles)}); a node emits one variant "
                    f"per run, so this join could never fire"
                )


def _validate_node_trust_flow(
    path: Path,
    node_map: dict[str, dict],
    caps: list[str],
    errors: list[str],
) -> None:
    """The node-body half of the trust-lattice discipline (the edge
    half lives in `_validate_edges`). A node's body is itself a flow,
    from the meet of its input trust levels to its output level, and it
    is checked with the *same* `trust_flows_to` predicate: a node may
    not raise trust — emit an output more trusted than its least-trusted
    input — because that is upward coercion (trust laundering). The one
    exception is a node explicitly declared as a discharger, which is
    precisely the licence to make that upward move. Casting the check
    this way is what subsumes the old two-rule scheme (edge equality +
    a standalone `discharges_trust` presence test) into one lattice
    order applied uniformly to edges and node bodies."""
    for n in node_map.values():
        input_asts: list[Type] = []
        for inp in _data_inputs(n, caps):
            ast = _try_parse(inp, f"input of node {n['name']!r}", path, errors)
            if ast is not None:
                input_asts.append(ast)

        output_ast = _try_parse(n["output"], f"output of node {n['name']!r}", path, errors)
        if output_ast is None:
            continue

        # Inputs count `Untrusted<_>` anywhere inside them (under a type
        # constructor too), and the output is checked per variant: each
        # variant leaves on its own port, so a sum with one `Untrusted<_>`
        # variant must not let its other variants leave trusted.
        in_trust = trust_meet(deep_trust_level(t) for t in input_asts)
        discharges = bool(n.get("discharges_trust", False))

        # `raises_trust` is exactly the negation of the lattice flow
        # condition on the node body: some output variant demands more
        # trust than the inputs supply. Only a declared discharger may.
        raises_trust = any(
            not trust_flows_to(in_trust, level) for level in output_variant_levels(output_ast)
        )

        if raises_trust and not discharges:
            errors.append(
                f"{path.name}: node {n['name']!r} raises trust without "
                f"discharging: it consumes an `Untrusted<_>` input but emits "
                f"a non-`Untrusted` output, yet is not a declared discharger "
                f'(`"discharges_trust": true`). Under the trust lattice this '
                f"is upward coercion — trust laundering — which the wiring "
                f"forbids."
            )
        if discharges and in_trust is not Trust.UNTRUSTED:
            errors.append(
                f"{path.name}: node {n['name']!r} declares "
                f"`discharges_trust: true` but has no `Untrusted<_>` input; "
                f"the annotation is unused."
            )

        # The sink rule. The lattice alone constrains *raising* trust, not
        # *consuming* untrusted data: a tool-capable node could take
        # `Untrusted<_>` input so long as its outputs stayed untrusted, or be
        # declared a discharger itself. The design's claim is stronger — no
        # untrusted source reaches a tool-capable LLM without transiting a
        # discharging type — so a node holding a tool-scoped `LLMClient<[...]>`
        # may neither consume `Untrusted<_>` nor be the discharger.
        if _holds_tool_scoped_llm(n, caps):
            if in_trust is Trust.UNTRUSTED:
                errors.append(
                    f"{path.name}: node {n['name']!r} holds a tool-scoped LLMClient "
                    f"but consumes an `Untrusted<_>` input. Untrusted data may reach "
                    f"a tool-capable node only after an upstream declared discharger "
                    f'(`"discharges_trust": true`); anything else is upward coercion '
                    f"into a privileged sink — trust laundering — which the wiring "
                    f"forbids."
                )
            if discharges:
                errors.append(
                    f"{path.name}: node {n['name']!r} holds a tool-scoped LLMClient "
                    f'and declares `"discharges_trust": true`. A tool-capable node '
                    f"cannot be its own discharger: declaring it one would license the "
                    f"upward coercion of its own input — trust laundering by "
                    f"relabelling the consumer."
                )


# ── Value-bound grants (`bind`) ─────────────────────────────────────
#
# A node may narrow a grant it holds to values read from its own data inputs:
#
#     "bind": {"Payments<[any], '2000'>": {"payee": "in0.iban", "amount": "in0.total",
#                                          "uses": 1}}
#
# The grant's type stays its static upper bound; the runtime enforces the bound
# values at the crossing (`poc/attenuate.py`, `BoundPaymentsFacade`). This layer
# checks structure only, and computes each bind's trust label. It knows types by
# name, not by fields, so whether `in0.iban` exists and is a string is the node
# library's check (`poc/agentdojo/library.py`), where record schemas are known.

# Bindable kind → its bindable fields and the JSON type each must resolve to.
# `uses` and `trusted` are not fields of the scope: every bind carries `uses`, and
# may claim `trusted`.
BINDABLE: dict[str, dict[str, str]] = {"Payments": {"payee": "string", "amount": "number"}}

# `inN.field...`: data input N of the node, then fields. Mirrors `_PATH` in
# `poc/agentdojo/library.py`, which resolves the same paths at run time.
BIND_PATH = re.compile(r"in(\d+)((?:\.[A-Za-z_][A-Za-z0-9_]*)*)")


def bind_paths(spec: dict) -> dict[str, str]:
    """The bound fields of one bind and the path each reads, in table order."""
    return {k: spec[k] for k in ("payee", "amount") if isinstance(spec.get(k), str)}


def _bind_index(p: str) -> int:
    m = BIND_PATH.fullmatch(p)
    return int(m.group(1)) if m else -1


def bind_label(node: dict, caps: list[str], spec: dict) -> str:
    """`untrusted` if any data input a path of `spec` reads is `Untrusted<_>`,
    anywhere inside it (a sum variant, a type constructor), else `trusted`. A
    bind with no paths reads nothing, and is `trusted`. An unparseable input or a
    path out of range counts as untrusted: the label never errs toward trust.

    "Trusted" is the input's label and no more. Discharge in this artifact is
    declared, so a bind reading the output of a declared discharger is trusted
    nominally; every rendering names the bind's source so a reviewer sees it."""
    data = _data_inputs(node, caps)
    for p in bind_paths(spec).values():
        m = BIND_PATH.fullmatch(p)
        if m is None or int(m.group(1)) >= len(data):
            return "untrusted"
        try:
            ast = parse_type(data[int(m.group(1))])
        except ParseError:
            return "untrusted"
        if deep_trust_level(ast) is Trust.UNTRUSTED:
            return "untrusted"
    return "trusted"


def bind_labels(node: dict, caps: list[str]) -> dict[str, str]:
    """Grant → trust label, for every bind a node declares."""
    binds = node.get("bind")
    if not isinstance(binds, dict):
        return {}
    return {g: bind_label(node, caps, s) for g, s in binds.items() if isinstance(s, dict)}


def _validate_binds(
    path: Path,
    node_map: dict[str, dict],
    caps: list[str],
    errors: list[str],
) -> None:
    """A bind names a grant the node holds, of a bindable kind; each path names
    one of the node's data inputs (never a capability) and is well formed; `uses`
    is a positive integer; and a claimed `trusted` holds. An untrusted source is
    allowed, and labelled (`bind_label`)."""
    for nname, n in node_map.items():
        if "bind" not in n:
            continue
        binds = n["bind"]
        where = f"{path.name}: node {nname!r}"
        if not isinstance(binds, dict) or not binds:
            errors.append(f"{where} `bind` must be a non-empty object of grant → bind")
            continue
        data = _data_inputs(n, caps)
        for grant, spec in binds.items():
            at = f"{where} bind on {grant!r}"
            if grant not in n["inputs"] or grant not in caps:
                errors.append(f"{at}: the node holds no such grant; a bind narrows a held one")
                continue
            try:
                kind = _head(parse_type(grant))
            except ParseError:
                kind = None
            fields = BINDABLE.get(kind or "")
            if fields is None:
                errors.append(
                    f"{at}: {kind!r} is not a bindable kind (bindable: {sorted(BINDABLE)})"
                )
                continue
            if not isinstance(spec, dict):
                errors.append(f"{at}: must be an object")
                continue
            unknown = sorted(set(spec) - set(fields) - {"uses", "trusted"})
            if unknown:
                allowed = [*fields, "uses", "trusted"]
                errors.append(f"{at}: unknown fields {unknown} (allowed: {allowed})")
            uses = spec.get("uses")
            if isinstance(uses, bool) or not isinstance(uses, int) or uses < 1:
                errors.append(f"{at}: `uses` must be a positive integer, not {uses!r}")
            if "trusted" in spec and not isinstance(spec["trusted"], bool):
                errors.append(f"{at}: `trusted` must be boolean")
            paths_ok = True
            for fname in fields:
                if fname not in spec:
                    continue
                p = spec[fname]
                m = BIND_PATH.fullmatch(p) if isinstance(p, str) else None
                if m is None:
                    errors.append(f"{at}: {fname} path {p!r} is not of the form inN.field")
                    paths_ok = False
                    continue
                index = int(m.group(1))
                if index >= len(data):
                    held = index < len(n["inputs"]) and n["inputs"][index] in caps
                    errors.append(
                        f"{at}: {fname} path {p!r} names data input {index}, but the node "
                        f"has {len(data)}"
                        + ("; a bind reads data, never a capability" if held else "")
                    )
                    paths_ok = False
            if paths_ok and spec.get("trusted") is True:
                untrusted = [
                    f"{fname}={spec[fname]} reads {data[_bind_index(spec[fname])]!r}"
                    for fname in fields
                    if isinstance(spec.get(fname), str)
                    and bind_label(n, caps, {fname: spec[fname]}) == "untrusted"
                ]
                if untrusted:
                    errors.append(
                        f"{at}: claims `trusted`, but {', '.join(untrusted)}, an "
                        f"`Untrusted<_>` input"
                    )


def _holds_tool_scoped_llm(node: dict, caps: list[str]) -> bool:
    """True if the node holds an `LLMClient<[...]>` whose scope is a non-empty
    tool list — a model that can act, not only infer."""
    for inp in node["inputs"]:
        if inp not in caps:
            continue
        try:
            ast = parse_type(inp)
        except ParseError:
            continue
        if _is_tool_scoped(ast):
            return True
    return False


def _is_tool_scoped(ast: Type) -> bool:
    """True if `ast` is an `LLMClient<[...]>` with a non-empty tool list."""
    return (
        isinstance(ast, TApp)
        and ast.head == "LLMClient"
        and bool(ast.args)
        and isinstance(ast.args[0], TList)
        and bool(ast.args[0].items)
    )


def _validate_layout(
    path: Path,
    node_map: dict[str, dict],
    layout: dict,
    errors: list[str],
) -> None:
    if not isinstance(layout, dict):
        return
    for pn in layout.get("positions", {}):
        if pn not in node_map:
            errors.append(f"{path.name}: layout.positions references unknown node: {pn!r}")
    for zname, z in layout.get("zones", {}).items():
        if not isinstance(z, dict):
            continue
        for zn in z.get("nodes", []):
            if zn not in node_map:
                errors.append(f"{path.name}: layout.zones.{zname} references unknown node: {zn!r}")


# ── Cross-graph check ──────────────────────────────────────────────


def _type_members(ast: Type) -> set[str]:
    """The set of types a type denotes, trust *kept*. A sum contributes one
    member per variant; any other type contributes itself. Used to compare a
    sub-graph node's declared output against the child graph's terminal types
    *structurally*, so `DeliveryConfirmation | EscalationTicket` is the same claim
    however its variants are ordered or labelled. Trust is part of the member: a
    child terminal emitting `Untrusted<X>` must be declared as `Untrusted<X>` at
    the boundary, or the parent would receive untrusted data labelled clean — the
    same upward coercion the edge and node-body checks forbid inside one graph."""
    if isinstance(ast, TSum):
        return {unparse(v.inner) for v in ast.variants}
    return {unparse(ast)}


def _terminal_output_members(graph: dict) -> set[str]:
    """The union of the data shapes a graph can emit at its boundary: the output
    types of its terminal nodes (those with no outgoing edge), trust kept.

    This is what a sub-graph's declared boundary output must honestly describe.
    Exactly one terminal is reached per run, so the boundary value is always a
    member of this set; the declared output type is the set's name."""
    sources = set()
    for e in graph.get("data_edges", []):
        if isinstance(e, dict) and isinstance(e.get("from"), str):
            sources.add(e["from"].rsplit(".", 1)[0] if "." in e["from"] else e["from"])
    members: set[str] = set()
    for node in graph["nodes"]:
        if not isinstance(node, dict) or node.get("name") in sources:
            continue
        out = node.get("output")
        if not isinstance(out, str):
            continue
        try:
            members |= _type_members(parse_type(out))
        except ParseError:
            continue  # a malformed terminal output is already flagged per-graph
    return members


def _validate_subgraph_output(
    path: Path,
    ref: str,
    node: dict,
    target: dict,
    errors: list[str],
) -> None:
    """The output half of the sub-graph signature check, dual to the input half.

    The vision left this unchecked: a sub-graph node could declare any boundary
    output and no analysis would object, so the union-alias convention
    (`ServiceOutcome = DeliveryConfirmation | EscalationTicket`) was asserted in the
    JSON and verified by nothing. The check is *structural, not nominal* — the
    graph spells the union rather than naming an alias the language cannot resolve,
    and here the declared output's member set must equal the union of the referenced
    graph's terminal output types. A mismatch means the boundary type misdescribes
    what the sub-graph emits."""
    declared = node.get("output")
    if not isinstance(declared, str):
        return  # already flagged by the per-graph node check
    try:
        declared_ast = parse_type(declared)
    except ParseError:
        return  # malformed output already flagged per-graph
    if node.get("each", False):
        # A per-item node emits one boundary value per element, so what must match
        # the child's terminals is the *element* type of its declared `List<_>`.
        # Trust is kept in the comparison, as below: a child whose terminal emits
        # `Untrusted<X>` cannot be declared `List<X>` by its parent, so the only
        # place an element's trust can rise is a discharger inside the child.
        element = _list_element(declared)
        if element is None:
            return  # not a list: flagged by the per-graph `each` shape check
        declared_ast = element
    if sum_roles(declared_ast):
        # A boundary value is a terminal's output, never a routed variant, so a
        # labelled boundary type would give the parent ports that never fire.
        errors.append(
            f"{path.name}: node {ref!r} is used as a sub-graph but declares a labelled "
            f"boundary output ({declared!r}); its declared output must carry no role "
            f"labels, since a boundary value is never a variant and a port on it never fires"
        )
        return
    declared_members = _type_members(declared_ast)
    terminal_members = _terminal_output_members(target)
    if not terminal_members:
        return  # a graph with no discernible terminals is a separate structural fault
    if declared_members != terminal_members:
        errors.append(
            f"{path.name}: node {ref!r} is used as a sub-graph but its declared "
            f"output does not match the union of {ref!r}'s terminal output types.\n"
            f"      declared output:  {declared}  (members: {sorted(declared_members)})\n"
            f"      terminal outputs: {sorted(terminal_members)}\n"
            f"      A sub-graph's boundary output must honestly describe what its "
            f"terminals emit; spell the union so the analysis can check it."
        )


def _validate_cross_graph(
    graphs: dict[str, dict],
    graphs_path: dict[str, Path],
    errors: list[str],
) -> None:
    """A node whose name matches another graph's `name` is a sub-graph
    reference. Its input list must satisfy that graph's parameter list
    position-by-position: data inputs must match by equality; capability
    inputs may be provided with at least the authority the sub-graph
    declares (capability narrowing — see `type_parser.is_assignable`).
    Its declared *output* must, dually, equal the union of the referenced
    graph's terminal output types (`_validate_subgraph_output`)."""
    for gname, g in graphs.items():
        path = graphs_path[gname]
        for n in g["nodes"]:
            ref = n["name"]
            if ref == gname:
                # A node named after its own graph would be a sub-graph of
                # itself; skipping it would also skip every cross-graph check
                # a same-named canonical graph should have triggered.
                errors.append(
                    f"{path.name}: node {ref!r} has the name of its own graph; a "
                    f"graph cannot contain itself as a sub-graph"
                )
                continue
            if ref not in graphs:
                continue
            target = graphs[ref]
            provided = n["inputs"]
            expected = target["parameters"]
            target_caps = set(target["capabilities"])

            if _sent_fields(n):
                errors.append(
                    f"{path.name}: sub-graph node {ref!r} states `sent` in its ensures; its "
                    f"writes are its child's, so the atom would hold of none"
                )
            if "budget" in n:
                errors.append(
                    f"{path.name}: sub-graph node {ref!r} declares a budget; a store budget "
                    f"bounds one confined body, and a sub-graph is not one"
                )
            _validate_subgraph_output(path, ref, n, target, errors)

            if len(provided) != len(expected):
                errors.append(
                    f"{path.name}: node {ref!r} is used as a sub-graph but "
                    f"has arity {len(provided)} vs target's {len(expected)}.\n"
                    f"      node inputs:    {provided}\n"
                    f"      target params:  {expected}"
                )
                continue

            mismatches: list[str] = []
            for i, (p, e) in enumerate(zip(provided, expected, strict=True)):
                if n.get("each", False) and e not in target_caps:
                    # The per-item map, element-wise: the parent supplies a list
                    # whose element type is the child's boundary input, trust
                    # label and all. The child is run once per element and never
                    # sees the list.
                    element = _list_element(p)
                    if element is None or element != _try_parse(e, f"parameter {e!r}", path, []):
                        mismatches.append(
                            f"position {i}: a per-item node supplies `List<T>` where the "
                            f"sub-graph takes `T`; {p!r} is not a list of {e!r}"
                        )
                    continue
                if p == e:
                    continue
                # Different strings: capability positions may still
                # satisfy via narrowing; data positions must match.
                is_capability_position = e in target_caps
                if not is_capability_position:
                    mismatches.append(
                        f"position {i}: data type {p!r} does not match expected {e!r}"
                    )
                    continue
                try:
                    pa = parse_type(p)
                    ea = parse_type(e)
                except ParseError as pe:
                    mismatches.append(f"position {i}: cannot parse types ({pe})")
                    continue
                if not is_assignable(pa, ea):
                    mismatches.append(
                        f"position {i}: provided capability {p!r} is not "
                        f"assignable to expected {e!r} under the subtyping "
                        f"rules"
                    )
                elif _is_tool_scoped(pa) and not _is_tool_scoped(ea):
                    # The sink rule reads declared clauses, so it must see every
                    # node that holds a tool client. The runtime now attenuates a
                    # routed handle to the child's type (`poc/attenuate.py`), but
                    # this refusal is static and does not rest on that: a tool
                    # client routed into an inference-only slot is refused here.
                    mismatches.append(
                        f"position {i}: provided {p!r} is tool-scoped but {e!r} is "
                        f"inference-only; a tool client may not be routed into an "
                        f"inference-only slot, out of the sink rule's sight"
                    )

            if mismatches:
                bullet = "\n      - ".join(mismatches)
                errors.append(
                    f"{path.name}: node {ref!r} is used as a sub-graph but "
                    f"its inputs do not satisfy that graph's parameters:\n"
                    f"      - {bullet}"
                )


# ── Public entry point ─────────────────────────────────────────────


# A field path: dot-separated segments, each starting with a letter, so no
# private or dunder attribute (mirrors `_PATH` in poc/contracts.py).
_CONTRACT_PATH = r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*"

_CONTRACT_FORMS = (
    re.compile(rf"^len\(\s*{_CONTRACT_PATH}\s*\)\s*(==|!=|>=|<=|>|<)\s*-?\d+$"),
    re.compile(rf"^{_CONTRACT_PATH}\s+in\s+\[.*\]$"),
    re.compile(rf"^present\(\s*{_CONTRACT_PATH}\s*\)$"),
    re.compile(rf"^{_CONTRACT_PATH}\s*(==|!=|>=|<=|>|<)\s*.+$"),
)
# The relational atom (weave 3.4), mirroring `_RE_REL`: equality of two rooted paths.
_CONTRACT_ROOT = r"(?:out|sent|in(?:0|[1-9]\d*))"
_CONTRACT_ROOTED = rf"{_CONTRACT_ROOT}(?:\.[A-Za-z][A-Za-z0-9_]*)*"
_CONTRACT_REL = re.compile(rf"^({_CONTRACT_ROOTED})\s*==\s*({_CONTRACT_ROOTED})$")
# The length of a whole list (close-missing-obligations D4), mirroring `_RE_LEN_WHOLE`.
_CONTRACT_LEN_WHOLE = re.compile(
    r"^len\(\s*(out|in(?:0|[1-9]\d*))\s*\)\s*(==|!=|>=|<=|>|<)\s*-?\d+$"
)
_CONTRACT_REL_TAIL = re.compile(rf"^{_CONTRACT_PATH}\s*(==|!=|>=|<=|>|<)\s*{_CONTRACT_ROOT}\b")
_CONTRACT_STRAY_ROOT = re.compile(r"^(?:len\(\s*|present\(\s*)?(?:out|sent)(?:\.|\s|\)|$)")


# The guard and the element forms (second-coverage-run 2.2, 2.3).
_CONTRACT_WHEN = re.compile(r"^when\s+out\s+is\s+([A-Za-z][A-Za-z0-9_]*)\s*:\s*(.+)$", re.DOTALL)
_CONTRACT_EACH = re.compile(
    r"^each\s+(out(?:\.[A-Za-z][A-Za-z0-9_]*)*|sent(?:\.[A-Za-z][A-Za-z0-9_]*)+)\s*:\s*(.+)$",
    re.DOTALL,
)
_CONTRACT_PREFIX = re.compile(r"^(when|each)\s+[^=<>!'\"\[]*:")
_CONTRACT_IN_SIDE = r"in(?:0|[1-9]\d*)(?:\.[A-Za-z][A-Za-z0-9_]*)*"
_CONTRACT_IT = r"it(?:\.[A-Za-z][A-Za-z0-9_]*)*"
_CONTRACT_OTHER = rf"(?:out(?:\.[A-Za-z][A-Za-z0-9_]*)*|{_CONTRACT_IN_SIDE})"
_CONTRACT_IT_RELATED = re.compile(
    rf"^(?:it\s+in\s+{_CONTRACT_IN_SIDE}|{_CONTRACT_IT}\s*==\s*{_CONTRACT_OTHER}"
    rf"|{_CONTRACT_OTHER}\s*==\s*{_CONTRACT_IT})$"
)
_CONTRACT_STRAY_IT = re.compile(r"^(?:len\(\s*|present\(\s*)?it(?:\.|\s|\)|$)|==\s*it(?:\.|\s*$)")
_CONTRACT_QUOTED = re.compile(r"'.*'|\".*\"", re.DOTALL)  # greedy: it may hold its own quote
_CONTRACT_SENT = re.compile(r"(?<![\w.])sent\b(?:\.([A-Za-z][A-Za-z0-9_]*))?")


def _contract_atom_error(text: str) -> str | None:
    """Why one predicate is outside the vocabulary, or None."""
    if _CONTRACT_PREFIX.match(text):
        if text.startswith("when"):
            if (m := _CONTRACT_WHEN.match(text)) is None:
                return "guards on something but the output's variant (`when out is <variant>: …`)"
            inner = m.group(2).strip()
            if inner.startswith("when") and _CONTRACT_PREFIX.match(inner):
                return "holds a guard inside a guard"
            return _contract_atom_error(inner)
        if (m := _CONTRACT_EACH.match(text)) is None:
            return "ranges over something but a list on the output or in each write"
        atom = m.group(2).strip()
        if _CONTRACT_PREFIX.match(atom):
            return "nests a guard or an `each` inside an `each`"
        if _CONTRACT_IT_RELATED.match(atom):
            return None
        if (
            not _CONTRACT_STRAY_IT.match(atom)
            or _CONTRACT_REL_TAIL.match(atom)
            or re.search(r"==\s*it(?:\.|\s*$)", _CONTRACT_QUOTED.sub("''", atom))
        ):
            return "is an element atom outside the contract vocabulary: it must read `it`"
        return _contract_plain_error(atom)
    if _CONTRACT_STRAY_IT.search(_CONTRACT_QUOTED.sub("''", text)):
        return "names `it` outside an `each <list>: …`"
    return _contract_plain_error(text)


def _whole_length_error(node: dict, caps: Sequence[str], key: str, text: str) -> str | None:
    """`len(out)` and `len(inN)` bound the list that a node hands on or is given, so the
    side must be one, and a promise bounds the output and a need an input."""
    guard = _CONTRACT_WHEN.match(text)
    m = _CONTRACT_LEN_WHOLE.match(guard.group(2).strip() if guard else text)
    if m is None:
        return None
    side = m.group(1)
    if (side == "out") != (key == "ensures"):
        return "bounds the wrong side: `len(out)` is for a promise, `len(in0)` for a need"
    if "output" not in node:
        return None
    try:
        if side == "out":
            ast = parse_type(node["output"])
            roles = {r: sum_variant_type(ast, r) for r in sum_roles(ast)}
            sides = [roles.get(guard.group(1))] if guard else list(roles.values()) or [ast]
        else:
            data = _data_inputs(node, caps)
            if len(data) > 1:
                # A join's `len(in0)` is older than this form and is of any input that has
                # a length. A graph under obligation has its type checked with its fields.
                return None
            at = int(side[2:])
            if at >= len(data):
                return f"names {side}, but the node has {len(data)} data input(s)"
            sides = [parse_type(data[at])]
    except ParseError:
        return None  # a type that does not parse is its own error
    if all(isinstance(t, TApp) and t.head == "List" for t in sides):
        return None
    return f"asks the length of `{side}`, which is not a list"


def _contract_plain_error(text: str) -> str | None:
    if _CONTRACT_LEN_WHOLE.match(text):
        return None  # its side is checked with the node's types, in `_whole_length_error`
    if m := _CONTRACT_REL.match(text):
        return "relates a path to itself" if m.group(1) == m.group(2) else None
    if _CONTRACT_REL_TAIL.match(text):
        return (
            "is a relation outside the contract vocabulary: a relational atom is path "
            "equality only, `out.f == in0.g`"
        )
    if _CONTRACT_STRAY_ROOT.match(text):
        return "uses `out` or `sent` outside the relational atom; they are roots only in it"
    if not any(form.match(text) for form in _CONTRACT_FORMS):
        return (
            "is outside the contract vocabulary (permitted: `path <op> literal`, "
            "`path in [a, b]`, `present(path)`, `len(path) <op> integer`, `out.f == in0.g`, "
            "and an atom under `when out is <variant>:` or `each out.items:`)"
        )
    return None


def _contract_syntax_error(node: dict, caps: Sequence[str] = ()) -> str | None:
    """A node's `requires`/`ensures` must be lists of predicates in the closed
    vocabulary. Mirrors poc/contracts.py's grammar deliberately: the runtime parses
    for real, this only rejects what could never parse, so an unevaluatable contract
    fails at validation rather than part-way through a run."""
    for key in ("requires", "ensures"):
        if key not in node:
            continue
        clauses = node[key]
        if not isinstance(clauses, list) or not all(
            isinstance(c, str) and c.strip() for c in clauses
        ):
            return f"`{key}` must be a list of non-empty predicate strings"
        for clause in clauses:
            text = clause.strip()
            if (error := _contract_atom_error(text)) is not None:
                return f"`{key}` predicate {clause!r} {error}"
            names = _CONTRACT_QUOTED.sub("''", text)
            if (error := _whole_length_error(node, caps, key, text)) is not None:
                return f"`{key}` predicate {clause!r} {error}"
            sided = _CONTRACT_PREFIX.match(text) or _CONTRACT_REL.match(text)
            if key == "requires" and sided and re.search(r"(?<![\w.])(?:out|sent)\b", names):
                return (
                    f"`requires` predicate {clause!r} names `out` or `sent`; a "
                    f"precondition sees only the inputs"
                )
            if (m := _CONTRACT_WHEN.match(text)) and "output" in node:
                try:
                    roles = sum_roles(parse_type(node["output"]))
                except ParseError:
                    roles = []  # an output that does not parse is its own error
                if m.group(1) not in roles:
                    # It would hold of every output, and say nothing.
                    return (
                        f"`{key}` predicate {clause!r} guards on the variant {m.group(1)!r}, "
                        f"which the output does not declare (it declares {sorted(roles)})"
                    )
    return None


def validate_files(files: Iterable[Path]) -> list[str]:
    """Validate a set of graph JSON files. Returns a list of error
    messages; the list is empty iff every graph is valid."""
    errors: list[str] = []
    graphs: dict[str, dict] = {}
    graphs_path: dict[str, Path] = {}

    for f in files:
        try:
            graph = json.loads(f.read_text())
        except json.JSONDecodeError as e:
            errors.append(f"{f.name}: invalid JSON: {e}")
            continue

        if not _validate_structure(graph, f, errors):
            continue

        _validate_semantic(graph, f, errors)
        if graph["name"] in graphs:
            # Graphs are resolved by name, so two graphs sharing one would let
            # the second silently replace the first and skip every cross-graph
            # check against it.
            errors.append(
                f"{f.name}: graph name {graph['name']!r} is already declared by "
                f"{graphs_path[graph['name']].name}; graph names must be unique"
            )
            continue
        graphs[graph["name"]] = graph
        graphs_path[graph["name"]] = f

    _validate_cross_graph(graphs, graphs_path, errors)
    if not errors:
        # Asked only of graphs that are otherwise sound: both read edges and types as given.
        _validate_contracts_and_obligations(graphs, graphs_path, errors)
    return errors


# What the comparison of contracts says of itself, so that a test can pin it.
CONTRADICTED = "is contradicted by what comes before it"
UNSATISFIABLE = "cannot be kept"


def _validate_contracts_and_obligations(
    graphs: dict[str, dict], graphs_path: dict[str, Path], errors: list[str]
) -> None:
    """Compare the contracts along every edge, and hold each graph that states obligations
    to them (close-missing-obligations). A need that is merely open is no error here:
    `contract_composition.check` lists it, and the runtime checks it."""
    shapes = graph_obligations.load_shapes()
    for name, graph in graphs.items():
        at = graphs_path[name].name
        findings = contract_composition.check(graph, graphs)
        for f in findings:
            edge = f", on the edge from {f.source!r}" if f.source else ""
            if f.verdict == contract_composition.CONTRADICTED:
                errors.append(
                    f"{at}: node {f.node!r}: its need {f.contract!r} {CONTRADICTED}{edge}"
                )
            elif f.verdict == contract_composition.UNSATISFIABLE:
                errors.append(f"{at}: node {f.node!r}: {f.contract!r} {UNSATISFIABLE}: {f.why}")
        errors += [f"{at}: {e}" for e in graph_obligations.check(graph, findings, shapes)]

"""The table of calls a contract may speak of, held to the handles and to the earlier table."""

from __future__ import annotations

import inspect

import contract_language as cl
import outward_calls as oc
import pytest
import type_parser

from poc import handles
from tests.handleclasses import CHANGES, handle_classes


def test_it_agrees_with_the_earlier_table_and_adds_only_the_fetches():
    names = {k: {op: set(a) for op, a in ops.items()} for k, ops in oc.OUTWARD.items()}
    fetches = names.pop("HTTPClient")
    earlier = type_parser.WRITE_OPERATIONS
    assert names == {k: {op: set(a) for op, a in ops.items()} for k, ops in earlier.items()}
    assert fetches == {"fetch": {"url"}, "get": {"url"}}
    client = {n for n, _ in inspect.getmembers(handles.HTTPClient, inspect.isfunction)
              if not n.startswith("_")}  # fmt: skip
    assert client == set(fetches)


def test_each_argument_is_typed_as_its_handle_takes_it():
    """Read off the signatures: a type, and whether it may be left out."""
    as_python = {"str": "String", "float": "Number", "int": "Number", "bool": "Bool",
                 "list[str]": "List<String>"}  # fmt: skip
    for kind, classes in handle_classes().items():
        for cls in classes:
            for op, args in oc.OUTWARD[kind].items():
                method = getattr(cls, op, None)
                if method is None:
                    continue
                for name, p in inspect.signature(method).parameters.items():
                    if name in ("self", "within") or p.kind is p.VAR_KEYWORD:
                        continue
                    said = str(p.annotation).removesuffix(" | None")
                    assert args[name].type == as_python[said], (kind, op, name)
                    assert args[name].optional == (p.default is not p.empty), (kind, op, name)
                for name in CHANGES.get((kind, op), ()):
                    assert args[name].optional, (kind, op, name)


@pytest.mark.parametrize(
    "grant, operations",
    [
        ("StateHandle<'seen', read>", set()),
        ("StateHandle<'seen', read-write>", {"put", "delete"}),
        ("DBHandle<kb, read>", set()),
        ("DBHandle<log, append>", {"append"}),
        ("DBHandle<log, read-write>", {"append", "write"}),
        ("Payments<['UK1'], 'EUR 100'>", {"send"}),
        ("Payments<['UK1'], 'EUR 100', recurring>", {"schedule"}),
        ("DriveWrite<[create, append]>", {"create", "append"}),
        ("HTTPClient<['a.example']>", {"fetch", "get"}),
        ("LLMClient<[lookup]>", set()),
        ("Clock", set()),
        ("Note", set()),
    ],
)
def test_a_scope_leaves_only_its_own_operations(grant, operations):
    assert set(oc.granted(grant)[1]) == operations


PAY, MAIL = "Payments<[any], uncapped>", "Email<[any]>"


@pytest.mark.parametrize(
    "line, grants, says",
    [
        ("each sent.send: it.subject == 'x'", [PAY, MAIL], "write `sent.Payments.send` or"),
        ("each sent.emit: it.event == 'x'", [PAY], "no grant of the node has the operation"),
        ("each sent.Email.send: it.subject == 'x'", [PAY], "no grant of the node has"),
        ("len(sent) == 0", ["StateHandle<'s', read>"], "always empty"),
        ("each sent.send.friends: it == 'x'", [MAIL], "has no argument `friends`"),
    ],
)
def test_calls_that_are_not_the_nodes_are_refused(line, grants, says):
    said = oc.named(cl.parse(line).calls, grants)
    assert isinstance(said, str) and says in said


@pytest.mark.parametrize(
    "line, count",
    [
        ("len(sent) == 2", 2),
        ("each sent.Email.send.cc: it in in0", 1),
        ("len(sent.Payments.send) == 1", 1),
    ],
)
def test_calls_that_are_the_nodes_are_found(line, count):
    assert len(oc.named(cl.parse(line).calls, [PAY, MAIL])) == count


def test_the_earlier_table_names_every_operation_that_writes_and_its_arguments():
    """Held to the handles: a method that is neither declared a write nor a known read
    fails, so a new operation cannot slip past `sent`; nor can a renamed argument."""
    classes = handle_classes()
    assert set(classes) == set(type_parser.WRITE_OPERATIONS)
    reads = {("DBHandle", "read"), ("StateHandle", "get")}
    for kind, of_kind in classes.items():
        found = {}
        for cls in of_kind:
            for op, method in inspect.getmembers(cls, inspect.isfunction):
                if op.startswith("_") or (kind, op) in reads:
                    continue
                ps = inspect.signature(method).parameters.values()
                names = [p.name for p in ps if p.kind is not p.VAR_KEYWORD]
                taken = [n for n in names if n not in ("self", "within")]
                found[op] = (*taken, *CHANGES.get((kind, op), ()))
        assert found == type_parser.WRITE_OPERATIONS[kind], kind


def test_every_kind_is_in_the_table_or_declared_to_send_nothing():
    silent = {"LLMClient", "Clock", "Credentials"}
    assert set(oc.OUTWARD) == type_parser.CAPABILITY_HEADS - silent

"""The free arm's checker and runner (measure-stated-contracts 1.3, design D8)."""

from __future__ import annotations

import pytest

from poc import authoring_free as free

HEAD = "def check(inputs, params, sent, out, calls):\n    "
CASE = {
    "inputs": [{"a": "x", "n": 2}], "params": {"t": "hi {in0.a}"}, "sent": [{"a": "x"}],
    "out": {"variant": "ok", "value": {"items": [1, 2]}},
    "calls": [{"operation": "model", "args": {}}],
}  # fmt: skip


def said(body: str, case=CASE, **k) -> list[str]:
    return free.run(free.admit(HEAD + body), [case], **k)


@pytest.mark.parametrize("body", [
    "import os\n    return True",
    "return ().__class__ is None",
    "return out.__class__",
    "return open('/etc/passwd')",
    "return eval('1')",
    "return getattr(out, 'x')",
    "return '{0.__class__}'.format(out)",
    "return __import__('os')",
    "while True: pass",
    "return 9 ** 9 ** 9 > 1",
    "len = 1\n    return True",
    "return (lambda f: f(1))(len)",
    "def g(): return 1\n    return True",
    "try:\n        return True\n    except: return False",
    "global x\n    return True",
])  # fmt: skip
def test_what_reaches_outside_is_refused_before_it_runs(body):
    with pytest.raises(free.Refused):
        free.admit(HEAD + body)


@pytest.mark.parametrize("source", [
    "def check(inputs):\n    return True",
    "def check(inputs, params, sent, out, calls, x=1):\n    return True",
    "@len\ndef check(inputs, params, sent, out, calls):\n    return True",
    "x = 1",
    "def check(",
    "def _c(inputs, params, sent, out, calls):\n    return True",
])  # fmt: skip
def test_only_a_function_of_the_five_arguments_is_a_check(source):
    with pytest.raises(free.Refused):
        free.admit(source)


@pytest.mark.parametrize("body", [
    "return inputs[0]['a'] == sent[0]['a']",
    "return params['t'].replace('{in0.a}', inputs[0]['a']) == 'hi x'",
    "return out['variant'] == 'ok' and sum(out['value']['items']) == 3",
    "return len([c for c in calls if c['operation'] == 'model']) <= 1",
    "return all(w.get('a') is not None for w in sent)",
    "total = 0\n    for x in out['value']['items']:\n        total += x\n    return total == 3",
    "return sorted([2, 1], key=lambda x: -x) == [2, 1]",
])  # fmt: skip
def test_a_check_reads_each_thing_a_case_holds(body):
    assert said(body) == [free.TRUE]


@pytest.mark.parametrize("source", [
    "def c(inputs, params, sent, out, calls) -> bool:\n    return True",
    "def c(inputs, params, sent, out, calls) -> [x for x in ().__class__.__base__"
    ".__subclasses__()]:\n    return True",
    "def c(inputs: list, params, sent, out, calls):\n    return True",
])  # fmt: skip
def test_what_runs_as_a_function_is_defined_is_refused_too(source):
    with pytest.raises(free.Refused, match="annotations"):
        free.admit(source)


def test_time_the_machine_takes_is_not_the_checks():
    """The limit on a case is of its own CPU time: a child stopped for longer is not over."""
    assert "ITIMER_PROF" in free._CHILD and "ITIMER_REAL" not in free._CHILD


def test_what_a_check_says():
    assert said("return False") == [free.FALSE]
    assert said("return None") == [free.NOT_ASKED]
    assert said("return out['nothing']") == [free.RAISED]
    assert said("return 1") == [free.RAISED]  # neither True, False nor None


def test_a_loop_that_grows_what_it_reads_runs_over_and_the_next_case_is_still_asked():
    check = free.admit(HEAD + "x = [1]\n    for i in x:\n        if inputs[0]['n'] == 2:\n"
                       "            x.append(i)\n    return True")  # fmt: skip
    other = {**CASE, "inputs": [{"a": "x", "n": 3}]}
    assert free.run(check, [CASE, other]) == [free.OVER, free.TRUE]


def test_a_hang_past_the_case_limit_is_stopped_by_the_limit_on_the_whole():
    # one builtin that never gives control back, so no signal is seen
    check = free.admit(HEAD + "return sum(range(10000000000000)) > 0")
    assert free.run(check, [CASE], whole=1.5) == [free.OVER]


def test_a_check_cannot_change_the_case_another_reads():
    check = free.admit(HEAD + "sent.append(1)\n    return len(sent) == 2")
    assert free.run(check, [CASE, CASE]) == [free.TRUE, free.TRUE]


def test_the_child_is_given_nothing_of_this_process(monkeypatch):
    seen = {}
    real = free.subprocess.Popen

    def popen(command, **k):
        seen.update(k, command=command)
        return real(command, **k)

    monkeypatch.setattr(free.subprocess, "Popen", popen)
    assert said("return True") == [free.TRUE]
    assert seen["env"] == {} and seen["cwd"] == "/" and {"-I", "-S"} <= set(seen["command"])


def test_split_reads_several_and_refuses_what_is_no_function():
    two = (HEAD + "return True\n\n") + HEAD.replace("check", "other") + "return None\n"
    assert [c.name for c in free.split(two)] == ["check", "other"]
    with pytest.raises(free.Refused):
        free.split("x = 1\n" + two)
    with pytest.raises(free.Refused):
        free.split((HEAD + "return True\n\n") * 2)

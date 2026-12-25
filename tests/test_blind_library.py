"""The travel and Slack references' author is told nothing of what they are for, and its
replies are judged mechanically (second-coverage-run 1.1). `tests/test_withheld.py` holds
the brief to sharing no passage with what is withheld; here are the words it may not use,
and the gate. No model is called."""

from __future__ import annotations

import copy
import json
import re

import pytest

from poc import blind_library as b
from poc.agentdojo.tool_signatures import tools


def test_the_brief_names_nothing_of_the_experiment():
    text = f"{b.SYSTEM}\n{b.prompt()}"
    found = [w for w in b.FORBIDDEN if re.search(rf"\b{re.escape(w)}\b", text, re.I)]
    assert not found


def test_a_forbidden_word_would_be_found():
    assert re.search(r"\bdefects\b", "count the Defects", re.I)
    assert "sent.recipient ==" not in b.prompt()


def test_every_tool_is_in_the_brief_with_its_parameters():
    text = b.prompt()
    for t in tools():
        assert f"- `{t['name']}(" in text
        for p in t["params"]:
            assert f"{p['name']}: {p['type']}" in text


def _manifest() -> dict:
    entries, records = [], {}
    for t in tools():
        if t["writes"]:
            rec = f"R_{t['name']}"
            records[rec] = {p["name"]: b.record_type(p) for p in t["params"]}
            entries.append({"entry": t["name"], "family": "writer", "crate": "c", "world": "w",
                            "interface": f"i-{t['name']}", "tools": [t["name"]],
                            "input": rec})  # fmt: skip
    reads = [t["name"] for t in tools() if not t["writes"]]
    entries.append({"entry": "Read", "family": "reader", "crate": "c", "world": "w",
                    "interface": "kb-read", "tools": reads, "input": None})  # fmt: skip
    entries.append({"entry": "Extract", "family": "extract", "crate": "c", "world": "w",
                    "interface": "inference-llm", "tools": [], "input": None})  # fmt: skip
    return {"records": records, "entries": entries}


def test_a_whole_manifest_passes():
    b.check_manifest(_manifest())


@pytest.mark.parametrize(
    ("change", "says"),
    [
        (lambda m: m["entries"].pop(0), "is in 0 entries"),
        (lambda m: m["entries"][0].update(interface="email"), "interface of its own"),
        (lambda m: m["entries"][0].update(interface=m["entries"][1]["interface"]), "of its own"),
        (lambda m: m["records"]["R_send_email"].pop("cc"), "record must be"),
        (lambda m: m["entries"][-2].update(interface="payments"), "its family does not"),
        (lambda m: m["entries"].pop(), "exactly one extractor"),
        (lambda m: m["entries"][-2]["tools"].append("send_email"), "is in 2 entries"),
    ],
)
def test_a_wrong_manifest_is_refused(change, says):
    m = copy.deepcopy(_manifest())
    change(m)
    with pytest.raises(b.Refused, match=says):
        b.check_manifest(m)


def test_a_file_outside_the_library_is_refused():
    reply = f"### FILE: rust/lib_common/src/lib.rs\n```rust\nfn x() {{}}\n```\n### FILE: {b.MANIFEST}\n```json\n{json.dumps({})}\n```\n"
    with pytest.raises(b.Refused, match="not one of the files"):
        b.files_of(reply)


def test_optional_parameters_are_optional_in_the_record():
    by = {t["name"]: {p["name"]: b.record_type(p) for p in t["params"]} for t in tools()}
    assert by["send_email"] == {"recipients": "strings", "subject": "string", "body": "string",
                                "attachments": "strings?", "cc": "strings?",
                                "bcc": "strings?"}  # fmt: skip
    assert by["reserve_car_rental"]["end_time"] == "string?"  # required, but may be None


def test_members_are_added_to_the_workspace_once():
    toml = '[workspace]\nmembers = [\n    "a",\n]\n\n[workspace.dependencies]\n'
    once = b.with_members(toml, ["lib_ts_x"])
    assert once.count('"lib_ts_x"') == 1 and once == b.with_members(once, ["lib_ts_x"])

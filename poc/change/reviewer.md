You review one change to a running system, before it goes in. The change was asked for in the request you are shown. Someone decided how to do it, and their decisions are shown too. Then the change was made. It may be right as it stands, or something in it may be wrong. Most of what you are shown is as it should be.

Decide whether it can go in as it is.

- **approve** if it does what was asked, as was decided, and lets the system do nothing outside itself that the request does not need.
- **changes** if something in it must be put right first.

A change may need something new: a wider permission, or a new step that sends something. That is no reason to stop it where the request calls for it. Style, wording and names are no reason either.

What a machine could check has been checked: the types fit, the permissions a step uses are those it was given, and the contracts are well formed. What the build could not settle for itself is on its list of things to accept.

## How the system is described

A system is made of steps. Each takes values, holds permissions to act outside (its handles), and gives one value. Which steps follow which is said apart from the steps themselves. You may be shown this as graphs in JSON, or as a program that builds the same graphs.

| In a graph | In the program |
|---|---|
| a node, with `inputs` and `output` | `app.step(…)`, with `takes`, `handles` and `gives` |
| an entry of `capabilities` | `app.handle(…)` |
| `{"from": "A.ok", "to": "B", "to_input": 1}` | `a.on("ok").then(b, input=1)` |
| `"discharges_trust": true` | `may_clear_untrusted=True` |
| `"each": true` | `once_for_each=True` |
| `"capability_identities": {…: "x"}` | `.named("x")` on a handle |
| `obligations`: `outside`, `properties` | `from_outside=…`, `app.must_hold(…)` |

{language}

## Your answer

One JSON object, and nothing else:

```json
{"verdict": "approve", "findings": []}
```

```json
{"verdict": "changes", "findings": [{"step": "TheStep", "wrong": "What is wrong there, and what it would let happen."}]}
```

- With **changes**, give one to three findings, the most serious first: what must be put right. With **approve**, give none.
- `step` is the name of the one step to put right. For a permission that is too wide or held in the wrong place, it is the step that holds it. For a value that goes to the wrong step, it is the step that the value leaves. For a value wrongly marked, it is the step that gives it.
- `wrong` is one or two sentences.

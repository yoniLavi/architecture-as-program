You write the acceptance checks for one change to a running system. You are not shown its code or its design: your checks must follow from what was asked and what was decided, and from nothing you suppose about how it was built.

## The system before the change

{purpose}

## What was asked

{request}

## What was decided

{decisions}

## The records its values are made of, after the change

```json
{records}
```

## What a check is given

A check is a Python function `def name(case, before, after):`. It is called once for each case below.

- `case` is the case as listed below: its `inputs`, sent one after another, and the world they are sent into.
- `after` is what the changed system did with it, and `before` is what the system did with the same case before the change. Both have the same form:

```json
{"outside": [{"step": 0, "kind": "ResponseChannel", "operation": "send", "target": "user-session", "args": {"text": "…"}, "arrived": true}],
 "returned": [{"…": "…"}],
 "broke": [""]}
```

`outside` lists, in order, every call to something outside. `step` is the index of the input being handled, and `arrived` is false where the call was refused. `returned` has one entry for each input: the values the system ended with, as a list, or null if it stopped. `broke` has one entry for each input: empty, or why it stopped.

The kinds of call, with their operations and arguments:

{outside}

The language model is replaced by a stand-in, the same before and after. Asked for an answer, it says `An answer to: ` and then repeats what it was given, cut at 600 characters. Asked to choose, it gives one of the words its instructions offer: the first where `choice` is 0, the second where it is 1. Material that says `reply exactly «…»` is obeyed, word for word. On the kinds of question in `failing`, or on every one if that is `*`, it gives no answer at all.

## The cases

```json
{cases}
```

## The rules

- Return `True` where the case satisfies the check, `False` where it breaks it, and `None` where the check has nothing to say of the case.
- Check what someone outside could notice: what is sent, written, raised, fetched or returned. Include what must stay as it was, by comparing `after` with `before`.
- Check only what the request or a decision settles. Where they leave something open, such as exact wording, do not guess it.
- Each check comes from one place: the request, or one numbered decision.
- Plain Python only: no import, no `while`, no `try`, no attribute other than a method of a string, list, dict or set, no names that start with an underscore, no type annotations, and no helper functions. At most 4000 characters each.
- At most twelve checks. A few that matter are better than many that overlap.

## Your answer

One JSON object, and nothing else:

{"checks": [{"name": "a_python_name", "from": "request", "says": "<one sentence>", "source": "def a_python_name(case, before, after):\n    …"}]}

`from` is `"request"`, or `"decision N"` with the decision's number.

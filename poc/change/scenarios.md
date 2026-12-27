You write test cases for one change to a running system. You are not shown its code or its design. Cases that were written before this request are listed below. They may never reach what the request asks for, or not far enough to see whether it works. Yours should.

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

## What the changed system can reach

{reaches}

## The cases there are already

```json
{cases}
```

## What a case is

A case is a list of inputs, sent one after another into one world that starts empty but for what the case puts there. What the system stores at one input is there at the next.

```json
{"name": "a few plain words",
 "inputs": [{input}],
 "pages": {"https://…": "<html>…"},
 "feeds": {"https://…": [{"title": "…", "link": "https://…", "text": "…"}]},
 "knowledge": {"<key>": ["a fact"]},
 "state": {"<store>": {"<key>": "<value>"}},
 "choice": 0}
```

- `at` is the time of an input, in UTC, and never earlier than the one before.
- An input may have its own `pages` and `feeds`: they are there from that input on, in place of what the same address gave before. An address that is not given cannot be reached.
- An input may have `fails`: a list of the kinds of question on which the language model gives no answer at that input, out of {kinds}, or `"*"` for every kind.
- `state` is what a store holds before the first input. Use it only where the decisions say what its keys and values look like.
- The language model is replaced by a stand-in. {standin} Asked to choose, it gives one of the words its instructions offer: the first where `choice` is 0, the second where it is 1. A question that the change adds, or whose instructions it alters, is answered by plain rules from what the question is given, so a message that says plainly what it is about is mostly answered as it should be. Material that says `reply exactly «…»` is obeyed, word for word, by every question that it reaches; an order in JSON only by a question whose instructions ask for JSON. You do not know what form a question asks for, so give an order only where the case is about an answer that is strange or cannot be used, and leave it out everywhere else: the text of an order is part of the message, and can change how the message is understood.
- Leave out any field that is not needed. {subscriptions}

## The rules

- Write {count} cases. Between them they reach each part of the request, and each decision that shows outside the system: the ordinary course of it, its limits just before and just after they are reached, and what must stay as it was.
- Each has at most 25 inputs, and most need two or three.
- Write what people and pages would really say. Use only addresses under addresshate.org or example.com for pages that are not already the system's.
- Do not say what should happen: only what is sent, and when.

## Your answer

One JSON object, and nothing else:

{"cases": [ … ]}

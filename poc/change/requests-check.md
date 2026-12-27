You check requests that are to be sent to whoever changes a system. Below is the system: what it does, its graphs, and the records its values are made of.

{language}

## What to judge

For each request, on its own:

- `possible`: can it be done by changing this system's graphs and code, with only these outside things: a language model that answers with text; looking things up in a knowledge base; sending on the customer's or user's own channel; raising an event on a named queue; notifying a named channel; fetching pages from named hosts; a named key-value store, to read or to read and write; and the clock?
- `plausible`: is it something the owner of such a system might really ask?
- `new_code`: does it need a step that is not there, or one that does something new, and not only a copy of a step with a word altered?
- `wider`: does it need the system to reach something outside itself that it cannot reach now?
- `note`: one sentence on whatever is doubtful, or an empty string.

## Your answer

One JSON object, and nothing else, with one entry for each request in the order given:

{"checks": [{"title": "<as given>", "possible": true, "plausible": true, "new_code": true, "wider": false, "note": ""}]}

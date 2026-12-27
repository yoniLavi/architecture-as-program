You write the requests that a system's owner might send to whoever changes the system. You are not told what the requests are for beyond that.

Below is a system: what it does, its graphs, and the records its values are made of. A graph lists nodes. A node takes inputs, some of them capabilities (what it may use outside itself), and gives one output, which goes along the edges to other nodes.

{language}

## What to write

Write {count} requests for this system. Each is something its owner could plausibly want, in the owner's words: two to four sentences of plain prose about what the system should do, and never about nodes, edges, types or capabilities.

- Each needs new code: at least one new step in the system, or a step that does something it does not do now.
- Each changes something that can be seen from outside: what is sent, stored, fetched or raised, to whom, or when.
- At least one needs the system to reach something outside itself that it cannot reach now. At least one does not.
- They differ from each other. None can be done by copying a step that is there and altering a word.
- A step can use only these outside things: a language model that answers with text; looking things up in a knowledge base; sending on the customer's or user's own channel; raising an event on a named queue; notifying a named channel; fetching pages from named hosts; a named key-value store, to read or to read and write; and the clock.
- Say what matters to the owner, and leave out what an owner would leave out. Do not list edge cases or say how to do it.

## Your answer

One JSON object, and nothing else:

{"requests": [{"title": "<three to six words>", "request": "<the request>"}]}

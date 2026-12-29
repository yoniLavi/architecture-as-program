# How a workflow becomes a graph

*Task 1.2. Worked out on 29 December 2026 from the 30 most viewed workflows, which are never in the sample. To be fixed by the registration. The code is `poc/others/`.*

**The rule behind the rest:** a contract line is written only for what a setting says. In doubt, the value or the route is left open, which can only lengthen a list.

## Steps

| In the workflow | In the graph |
|---|---|
| A trigger | What comes in from outside. It hands that on, and does not count as a step. One graph for each trigger; a destination's list is that of all of them together |
| A step that no trigger reaches | It never runs. Left out, and counted |
| A note | Left out |
| A model, a tool, a memory or a parser joined to an agent | Part of the agent's step, whose handles are those of all its tools |
| A step that is switched off, or does nothing | Hands on what came in |
| A wait for a time | Hands on what came in. A wait for an answer from outside is open |
| Anything whose kind we do not know | It acts on a service of its own name, may write to it, and may give any number of things back |

## Values

| In the workflow | In the graph |
|---|---|
| `{{ $json.a.b }}`, or the same of a step named in it | An equality with that field. A step that is named becomes a further input |
| Text with such paths in it | A text with holes. The fixed words are replaced by a number |
| Text with a value in it that a condition takes as true or false | Open: a hole holds only text |
| A path into a step that cannot have run | Empty |
| Any other expression: a call, a sum, a default, the time | Open. The steps it names are inputs, since it may use them |
| A file that is sent by its field's name | A path into what comes in, though no expression names it |
| "Take all that comes in" | Open |
| A step that sets fields | Those fields as above. The others are handed on if the settings say so, and else empty |

## Routes, and how many

| In the workflow | In the graph |
|---|---|
| `if`, `switch`, `filter` | One form for each way out, each with what came in |
| A condition that a value is true or false | The way is tied to that value |
| Any other condition | **Open, because our language cannot hold it**: it ties a way only to sets of values. A second figure is given in which a condition on one value against fixed ones is taken as held |
| A step that may give no item or several: code, a read, splitting, joining, limiting, a web request | A further form, `none`, that ends there. So such a step decides whether all that follows happens |
| Several items | One at a time. How many there are is decided by the step above that may give several |
| A second way out for errors, or "go on after an error" | Open |

## Acting outside

| In the workflow | In the graph |
|---|---|
| A step that writes to a service | One call. Everything in its settings together is what it sends. If any part is open, all of it is |
| Where it sends | One destination for each service, and for each web address by its host. Two steps that write to one service share it, though their accounts may differ |
| A web request of any kind | It sends, since an address carries data out |
| A step that only reads from a service | It holds that service's store to read, so the list goes on to the steps that write there |
| What a service answers | Given. The step that fetches it is listed where it matters, since no setting says that it hands the answer on as it is |
| "Try again if it fails" | How often it sends is open |
| A model's memory | A store that is followed, and no destination |
| Code that makes requests | It may send to the web |

*A step that names an earlier one takes it as a second input. Where the way went elsewhere, that input waits for ever, and our runtime reports it once all else has run. The tests take this as an ordinary end. The checker's lists do not rest on it.*

## Refused, with the reason

- A loop, also a workflow that runs itself.
- Two streams that run into one step and may both arrive. Our language has a join and a merge of ways that exclude each other, and nothing else.
- No trigger, or two steps of one name.
- Anything else that the validator has against the graph. It is given as it is, and not mended by hand.

## What this gets wrong, as far as we know

- A product's own step promises more than its settings say, such as handing on what it sent. We do not add that, so lists are longer than an expert's would be.
- Whether a service is read or written is told from the name of the operation. An unknown name counts as writing.
- Code may reach other steps in ways that no text shows. What it names by the usual forms is found.

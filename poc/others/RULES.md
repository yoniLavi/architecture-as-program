# How a workflow becomes a graph

*Worked out on 29 December 2026 from the 30 most viewed workflows, which are never in the sample, and mended after two rounds of review that day. Fixed by the registration. The code is beside this file.*

**The rule behind the rest:** a contract line is written only for what a setting says. In doubt, the value or the way is left open, which can only lengthen a list.

**What is left out of an export has n8n's default.** n8n does not export a setting that has its default. Each step's settings are first filled in from n8n's own published definitions (`n8n-nodes-base` and `@n8n/n8n-nodes-langchain`, both 3.7.5), for that step's version or the nearest one. A tool has the defaults of the step that it wraps. An option left out of a row in a group of options is filled in only where its default would take something from what comes in, such as the file of an attachment.

*Open* means that no contract line is written. *Tied* means that a contract line says which way is taken for which value, so that the question goes on to where the value comes from. *Not tied* means that nothing says it, and the step decides.

## Steps

| In the workflow | In the graph |
|---|---|
| A trigger: a kind that n8n itself puts among its triggers, or an old one (`cron`, `interval`, `start`) | What comes in from outside. It hands that on, and is no step to read. One graph for each trigger; a destination's list is that of all of them together |
| A step that no trigger reaches | It never runs. Left out, and counted |
| A note | Left out |
| A step that is switched off | Hands on what came in, by its first way out alone. No step to read |
| `noOp` | Hands on what came in. No step to read |
| `wait` for a time, or until one | Hands on what came in. It is a step to read, as every step is that is not said here to be none |
| `wait` for anything else | Open |
| `stopAndError` | Open. It ends there, and acts on nothing outside |
| What is joined to a model or to another step | Part of that step, whose handles are its own and those of all that is joined to it, at any depth. One that is switched off is left out |
| `code`, `function`, `functionItem`, `executeCommand`, `aiTransform`, `ssh` | Hand-written code. Open |
| A step whose kind n8n does not publish | Open, all it sends included. It may write to a service of its own name |

## Values

| In the workflow | In the graph |
|---|---|
| `{{ $json.a.b }}`, `$json["a"].b`, `$json.a[0]`, `$input.item.json.a`, `$input.first().json.a`, `$binary.a` | An equality with that field of what comes in |
| The same of a step that is named: `$('X').item`, `.first()`, `.last()`, `.all()[0]`, `$node["X"]`, `$node.X` | An equality with that field of the step's output, which becomes a further input. The step just before, if it is the only one that leads here, is what comes in and no further input |
| Text with such paths in it | A text with holes. The fixed words are replaced by a number. Only what stands between `{{` and `}}` is worked out; the rest is fixed text, though it look like a formula |
| The same with a value in it that a condition takes as true or false | Open: a hole holds only text |
| Any other expression: a call, `.length`, a sum, a default, the time, a whole item | Open. The steps it names are inputs, since it may use them |
| A step that is named and may have run: one that leads here, or one that lies beside it | An input, as above. n8n runs what lies side by side one after the other |
| A step that is named and cannot have run: it comes after, lies on another way out of one step, runs only from another trigger, or is not there | Open, and no input |
| A step that is named in a way that is worked out, such as `$(x)` | The workflow is refused. In code that uses `cheerio`, `$` is something else and is not read so |

## Setting fields (`set`)

| In the workflow | In the graph |
|---|---|
| A field and its value | That field, as under Values. A dot or a bracket in its name leads into a field |
| The fields that are not set | Kept as they came in, or else empty. Kept if: before version 3, `keepOnlySet` is off; from 3 to 3.2, `include` is not `none`; from 3.3, `includeOtherFields` is on |
| `include` is `selected` or `except`; a name that is an expression; raw JSON; `dotNotation` off | The whole step is open |
| Files | Kept or dropped, as n8n's code does it. Before version 3, kept if the fields are. From 3 to 3.3, only if the option `includeBinary` is on. From 3.4, if the other fields are kept, unless the option `stripBinary` is on. A field that is set to a file is open |

## Which way, and how many

| In the workflow | In the graph |
|---|---|
| `if`, `filter`, `switch` | One form for each way out, each with what came in. `filter`, and `switch` with no way for the rest, have a further form that gives nothing |
| One condition of the type "true or false", which asks whether one field of what comes in is true, or is false, and two ways out | The way is tied to that value |
| Any other condition, conditions of the old form, and those on a step that is named | **Not tied, because our language cannot hold it**: it ties a way only to sets of values. A second figure is given in which each way of a step is taken as tied, if all its conditions are on one field of what comes in and compare it with fixed things |
| A condition on a value that was settled before, so that one way is never taken | Not tied: our validator refuses a way that cannot be |
| `switch` or a classifier that may go several ways at once, with more than one in use | The workflow is refused |
| `set`, `wait`, and what works on each item by itself (`html`, `markdown`, `xml`, `crypto`, `dateTime`, `editImage`, `jwt`, `renameKeys`, `totp`, `executionData`) | One thing for each that comes in. What it holds is open, but for `set` and `wait` |
| Every other step, those that write and models among them | It may give nothing, or several: a further form, `none`, ends there. So such a step decides whether all that follows happens. What it hands on is open, for a step that writes too |
| Several items | One at a time. How many there are is decided by the step above that may give several |
| "Go on after an error", in any form | Open, but for the steps that hand on what came in |
| "Always give something" on an `if`, a `filter` or a `switch` | Open |
| `merge`, `compareDatasets` | Open. It has one input for each that is joined to it, or a single one if its inputs lie on ways that exclude each other |

## Acting outside

| In the workflow | In the graph |
|---|---|
| A step that acts on a service | It may write to it, unless it is known to read only |
| **The answer to the caller.** A `webhook`, a form or a `wait` whose response mode is `lastNode` or `streaming`, and a chat trigger with any mode but `responseNode(s)` | n8n gives the caller all that the last step gave. So each place where the run may end sends all that arrives there to `caller`. If it is given as it comes, the models write to `caller` too |
| Known to read only | Its operation, as set or by default, begins with `get`, `list`, `search` or `lookup` as a word of its own (`getAll`, `listTables`), or is `read`, `readRows`, `download`, `downloadFile`, `find`, `query`, `select`, `count`, `info`, `status`, `load`, `retrieve`, `mediaUrlGet`, `history`, `availability` or `keys`; or it is `rssFeedRead`, `hackerNews`, `openWeatherMap`, `wikipedia`, `toolSerpApi` or `readBinaryFile(s)`; or a vector store that loads or retrieves. Never a web request, whose address carries data out, nor `rocketchat`, `jinaAi` and `airtop`, whose reading does something outside |
| A step that only reads | It holds that service to read, so the list goes on to the steps that write there, on any trigger and wherever they stand. What it hands on is open. The same holds for a step on a list that may write to a service: it holds that service, and might read from it |
| A step that writes, with nothing joined to it | One call. Everything in its settings together is what it sends. If any part is open, all of it is |
| A setting that takes from what comes in though no expression says so: n8n's own text on it says that it does, or its name speaks of a file or an attachment. Only a setting that counts for the step's version and operation, at any depth of its options | A path to a file, if it is the plain name of one. Else the whole call is open, unless the setting is empty, off, `none` or `defineBelow` |
| "Take all that comes in": a value that begins with `autoMap`, `firstIncomingItem`, `allIncomingItems`, or any choice of which n8n's text says that it takes from what comes in | The whole call is open |
| Steps whose code sends the fields of what comes in, though no setting says so: `googleSheets` before version 3; `airtable`, `googleBigQuery` and `microsoftExcel` before 2; `coda`, `googleFirebaseCloudFirestore`, `googleFirebaseRealtimeDatabase`, `adalo`, `amqp`, `chargebee`; a form of `hubspot` | The whole call is open. The list was made by reading n8n's code at the same version |
| A step that starts another workflow | Its call is open: it hands on all that came in |
| "Try again if it fails"; something joined to it; a model; code | Its call is open |

**The name of a service** is that of the step's kind, a tool's as that of the step it wraps, with these exceptions:

| | |
|---|---|
| `httpRequest`, `graphql` and their tools | `web` and the host. If the host is worked out, or the address of the next page is, it may be any: the step may write to every host in the workflow, and to `web` |
| `respondToWebhook`, `respondToChat`, `chat`, `form` | `caller`: an answer goes outside |
| `executeWorkflow`, and its tool and retriever | `another-workflow` |
| `readWriteFile`, `readBinaryFile(s)`, `writeBinaryFile`, `localFile`, `executeCommand` | `disk` |
| Code, a tool of code included, that holds a usual form of a request (`fetch(`, `httpRequest`, `axios`, `require(`, `import(`, `curl`, `wget`, `requests.`, `urllib`, …) | As a request whose host is worked out |
| `ssh` | `ssh` |
| `evaluation` that sets outputs | The table that it writes them to. With any other operation it acts on nothing outside |
| A memory or a vector store that a service holds | That service: `memoryPostgresChat` and `vectorStorePGVector` are `postgres`, `memoryRedisChat` is `redis`, and so on |
| A kind that n8n does not publish | The last part of its kind |

**Followed, and no destination**, since nothing leaves by them: a model's memory that n8n keeps itself (`memoryBufferWindow`, `memoryManager`), what the workflow itself keeps between runs (`getWorkflowStaticData`), and a vector store in memory.

**Neither**: models, embeddings, parsers, splitters, loaders, rankers, retrievers, and the tools that think, calculate or ask a store that is joined to them. What a model is sent is not counted as acting outside, whatever it is asked to do (`openAi` that turns speech into text is a model too).

*A step that names an earlier one takes it as a second input. Where the way went elsewhere, that input waits for ever, and our runtime reports it once all else has run. The tests take this as an ordinary end. The checker's lists do not rest on it.*

## Not in the sample, with the reason counted

- Fewer than 8 steps to read, no trigger that is joined to a step, nothing that acts outside, two steps of one name, or a file we cannot read.

## Refused, with the reason

- A loop, also a workflow that runs itself.
- Two streams that run into one step and may both arrive. Our language has a join and a merge of ways that exclude each other, and nothing else.
- A step that may go several ways at once, steps that use each other's results, and a step that is named in a way that is worked out.
- Anything else that the validator has against the graph. It is given as it is, and not mended by hand.
- One that takes more than two minutes, and any fault of ours.

## What this gets wrong, as far as we know

- A product's own step promises more than its settings say, such as handing on what it sent. We do not add that, so lists are longer than an expert's would be.
- Whether a step only reads is told from the name of its operation. An unknown name counts as writing.
- With several items, both ways out of one step may run. A step that names one on the other way may then use its result, and we take that as not there. Such a list is too short. How many workflows have such a step is counted.
- A step that sends what comes in without a setting that says so, and that our reading of n8n's code missed, makes a list too short.
- Two steps that write to one service share a destination, though their accounts may differ.
- Which item of several goes with which is not in the graph.
- Code may reach other steps, or the outside, in ways that no text shows. What it uses by the usual forms is found.
- "Only for the first item" changes nothing here.

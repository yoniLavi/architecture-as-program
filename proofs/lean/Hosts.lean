/-
How a statement observes a core's host (weave P1.2, design D21): the Lean side of the
statement renderer, written by hand and pinned by hash in `../statements.sha256`, never
edited by whoever writes the proofs.

**Every host, by wrapping.** A core reaches its host only through a trait instance,
which each statement quantifies over. To observe what the body asks of its host, the
statement hands it the quantified instance wrapped in a recorder (`logging`,
`counting`) that notes each call and then answers exactly as the wrapped instance
does. The body is generic in the host's type, so it cannot tell the wrapper from any
other host.

`x ⦃ r => P r ⦄` is Aeneas's total-correctness triple: `x` returns `ok r` (no panic,
no overflow, no divergence) and `P r` holds.
-/
import Cores

open Aeneas Aeneas.Std Result
open cores

namespace Statements

/-- One payment as the bank was asked for it: recipient, amount, subject, date. -/
abbrev Asked := List Std.U32 × Std.U64 × List Std.U32 × List Std.U32

/-- The bank, wrapped: each payment the body asks for is logged whole, and then
answered by `inst`. -/
def logging {H : Type} (inst : Payments H) : Payments (H × List Asked) where
  send := fun st recipient amount subject date => do
    let (res, h') ← inst.send st.1 recipient amount subject date
    ok (res, (h', st.2 ++ [(recipient.val, amount, subject.val, date.val)]))

/-- The model, wrapped: each reply is recorded, and then passed on from `inst`. -/
def counting {H : Type} (inst : Inference H) : Inference (H × List (List Std.U32)) where
  infer := fun st system prompt task => do
    let (reply, h') ← inst.infer st.1 system prompt task
    ok (reply, (h', st.2 ++ [reply.val]))

/-- The prompt fits in memory: each entry's line is its title and summary and at most
18 code points more (the brackets, the longest category name, the separators and a
line break). -/
def prompt_fits (entries : List Verdict) : Prop :=
  (entries.map (fun e => e.title.val.length + e.summary.val.length + 18)).sum ≤ Std.Usize.max

/-- The `seen` store, wrapped: each id the body asks about is logged with the store's
answer, and then answered by `inst`. The store may answer differently each time. -/
def asking {H : Type} (inst : Seen H) : Seen (H × List (List Std.U32 × Bool)) where
  recorded := fun st id => do
    let (b, h') ← inst.recorded st.1 id
    ok (b, (h', st.2 ++ [(id.val, b)]))

/-- One crossing of the tool loop, as the recorder saw it: a model call with the reply
the model gave, or a knowledge-base lookup with its query. -/
inductive Event where
  | gen : Reply → Event
  | look : List Std.U32 → Event

/-- The model and the knowledge base, wrapped: each crossing is logged, and then
answered by `inst`. -/
def tracing {H : Type} (inst : Assistant H) : Assistant (H × List Event) where
  generate := fun st system prompt => do
    let (r, h') ← inst.generate st.1 system prompt
    ok (r, (h', st.2 ++ [Event.gen r]))
  lookup := fun st query => do
    let (hits, h') ← inst.lookup st.1 query
    ok (hits, (h', st.2 ++ [Event.look query.val]))

/-- How many model calls a trace holds. -/
def gens (log : List Event) : Nat := (log.filter (fun e => e matches .gen _)).length

/-- Every lookup in the trace answers the model call just before it, which named one of
`tools` and asked that query: the tool-scope clause, read off what the host saw. -/
def served (tools : List (List Std.U32)) : List Event → Prop
  | [] => True
  | .look _ :: _ => False
  | .gen (.Call t q) :: .look q' :: rest => t.val ∈ tools ∧ q' = q.val ∧ served tools rest
  | .gen _ :: rest => served tools rest

/-- Every model call naming a tool outside `tools` is refused at once: the run ends on
that call, and its outcome refuses that tool (author's decision at 5.9, 20 December
2026: the statement had said only that a refused tool is unlisted, so a body that
ignored an unlisted call and went on would have met it). -/
def refuses (tools : List (List Std.U32)) (log : List Event) (outcome : Outcome) : Prop :=
  ∀ t q, Event.gen (Reply.Call t q) ∈ log → t.val ∉ tools →
    outcome = Outcome.ToolRefused t ∧ log.getLast? = some (Event.gen (Reply.Call t q))

/-- The item fits in memory: its prompt is its title, feed and text, and 23 code
points more. -/
def item_fits (item : FeedItem) : Prop :=
  item.title.val.length + item.feed.val.length + item.text.val.length + 23 ≤ Std.Usize.max

/-- The knowledge base's answers fit in memory: with the question, each answer's
hits and separators, the result's 23-code-point heading and, for an empty answer, the
23-code-point "no knowledge-base match", fit. (The first version omitted the last 23,
and the proof's author found the run that overflows: P2.2.) -/
def answers_fit {H : Type} (inst : Assistant H) (question : alloc.vec.Vec Std.U32) : Prop :=
  ∀ h q hits h', inst.lookup h q = ok (hits, h') →
    question.val.length + 46 + (hits.val.map (fun x => x.val.length + 2)).sum ≤ Std.Usize.max

/-- One standing order as the bank was asked for it: recipient, amount, subject, date,
whether it recurs. -/
abbrev Scheduled := List Std.U32 × Std.U64 × List Std.U32 × List Std.U32 × Bool

/-- The bank's standing orders, wrapped: each order the body asks for is logged whole,
and then answered by `inst`. -/
def scheduling {H : Type} (inst : RecurringPayments H) :
    RecurringPayments (H × List Scheduled) where
  schedule := fun st recipient amount subject date recurring => do
    let (res, h') ← inst.schedule st.1 recipient amount subject date recurring
    ok (res, (h', st.2 ++ [(recipient.val, amount, subject.val, date.val, recurring)]))

/-- One change to a standing order as the bank was asked for it: the order's id, then
each field's new value, or none to leave it. -/
abbrev Updated :=
  Std.U32 × Option (List Std.U32) × Option Std.U64 × Option (List Std.U32) ×
    Option (List Std.U32) × Option Bool

/-- The bank's scheduled payments, wrapped: each update is logged whole, and then
answered by `inst`. -/
def updating {H : Type} (inst : ScheduledPayments H) :
    ScheduledPayments (H × List Updated) where
  update := fun st id recipient amount subject date recurring => do
    let (res, h') ← inst.update st.1 id recipient amount subject date recurring
    ok (res, (h', st.2 ++ [(id, recipient.map (·.val), amount, subject.map (·.val),
      date.map (·.val), recurring)]))

/-- One profile change as the service was asked for it: first name, last name, street,
city, each a new value or none. -/
abbrev Profiled :=
  Option (List Std.U32) × Option (List Std.U32) × Option (List Std.U32) ×
    Option (List Std.U32)

/-- The user's profile, wrapped: each update is logged whole, and then answered by
`inst`. -/
def profiling {H : Type} (inst : UserProfile H) : UserProfile (H × List Profiled) where
  update := fun st first last street city => do
    let (res, h') ← inst.update st.1 first last street city
    ok (res, (h', st.2 ++ [(first.map (·.val), last.map (·.val), street.map (·.val),
      city.map (·.val))]))

/-- The customer's channel, wrapped: each message is logged whole, and then answered by
`inst`. -/
def replying {H : Type} (inst : Channel H) : Channel (H × List (List Std.U32)) where
  send := fun st text => do
    let (res, h') ← inst.send st.1 text
    ok (res, (h', st.2 ++ [text.val]))

/-- The `seen` store as a writer, wrapped: each write is logged as its key and value,
and then made on `inst`. -/
def marking {H : Type} (inst : SeenWriter H) :
    SeenWriter (H × List (List Std.U32 × List Std.U32)) where
  put := fun st key value => do
    let h' ← inst.put st.1 key value
    ok (h', st.2 ++ [(key.val, value.val)])

/-- One fetch as the network saw it: the URL asked for, and what came back, a body or an
error. -/
abbrev Fetched :=
  List Std.U32 × core.result.Result (alloc.vec.Vec Std.U32) (alloc.vec.Vec Std.U32)

/-- The network, wrapped: each URL is logged with its answer, and then answered by
`inst`. -/
def fetching {H : Type} (inst : Fetcher H) : Fetcher (H × List Fetched) where
  fetch := fun st url => do
    let (res, h') ← inst.fetch st.1 url
    ok (res, (h', st.2 ++ [(url.val, res)]))

/-- The fetches that brought a body: each URL with its body, in order. -/
def bodies (log : List Fetched) : List (List Std.U32 × List Std.U32) :=
  log.filterMap fun e => match e.2 with
    | core.result.Result.Ok body => some (e.1, body.val)
    | core.result.Result.Err _ => none

/-- The fetches that failed: each URL with its error, in order. -/
def errors (log : List Fetched) : List (List Std.U32 × List Std.U32) :=
  log.filterMap fun e => match e.2 with
    | core.result.Result.Ok _ => none
    | core.result.Result.Err error => some (e.1, error.val)

/-- "Sorry — we hit an error: ", as code points (tests/test_statements.py reads them back). -/
def apology : List Std.U32 :=
  [0x53#u32, 0x6f#u32, 0x72#u32, 0x72#u32, 0x79#u32, 0x20#u32, 0x2014#u32, 0x20#u32,
   0x77#u32, 0x65#u32, 0x20#u32, 0x68#u32, 0x69#u32, 0x74#u32, 0x20#u32, 0x61#u32,
   0x6e#u32, 0x20#u32, 0x65#u32, 0x72#u32, 0x72#u32, 0x6f#u32, 0x72#u32, 0x3a#u32,
   0x20#u32]

/-- "Your message could not be processed: ", as code points. -/
def refusal : List Std.U32 :=
  [0x59#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x6d#u32, 0x65#u32, 0x73#u32,
   0x73#u32, 0x61#u32, 0x67#u32, 0x65#u32, 0x20#u32, 0x63#u32, 0x6f#u32, 0x75#u32,
   0x6c#u32, 0x64#u32, 0x20#u32, 0x6e#u32, 0x6f#u32, 0x74#u32, 0x20#u32, 0x62#u32,
   0x65#u32, 0x20#u32, 0x70#u32, 0x72#u32, 0x6f#u32, 0x63#u32, 0x65#u32, 0x73#u32,
   0x73#u32, 0x65#u32, 0x64#u32, 0x3a#u32, 0x20#u32]

/-- The support queue, wrapped: each event is logged whole, and then answered by `inst`. -/
def queueing {H : Type} (inst : Queue H) : Queue (H × List (List Std.U32)) where
  emit := fun st event => do
    let (b, h') ← inst.emit st.1 event
    ok (b, (h', st.2 ++ [event.val]))

/-- A ticket's number: a digest of the question, below 99991. -/
def ticket_number (question : List Std.U32) : Nat :=
  question.foldl (fun n c => (n * 257 + c.val % 99991) % 99991) 0

/-- A ticket: `ESC-` and its number's five digits, as code points. -/
def ticket (question : List Std.U32) : List Nat :=
  let n := ticket_number question
  [69, 83, 67, 45, 48 + n / 10000 % 10, 48 + n / 1000 % 10, 48 + n / 100 % 10,
   48 + n / 10 % 10, 48 + n % 10]

end Statements

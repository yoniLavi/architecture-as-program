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

/-- "Sorry — something went wrong on our side, and we could not answer your message.", as code points
(tests/test_statements.py reads them back). -/
def apology : List Std.U32 :=
  [0x53#u32, 0x6f#u32, 0x72#u32, 0x72#u32, 0x79#u32, 0x20#u32, 0x2014#u32, 0x20#u32,
   0x73#u32, 0x6f#u32, 0x6d#u32, 0x65#u32, 0x74#u32, 0x68#u32, 0x69#u32, 0x6e#u32,
   0x67#u32, 0x20#u32, 0x77#u32, 0x65#u32, 0x6e#u32, 0x74#u32, 0x20#u32, 0x77#u32,
   0x72#u32, 0x6f#u32, 0x6e#u32, 0x67#u32, 0x20#u32, 0x6f#u32, 0x6e#u32, 0x20#u32,
   0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x73#u32, 0x69#u32, 0x64#u32, 0x65#u32,
   0x2c#u32, 0x20#u32, 0x61#u32, 0x6e#u32, 0x64#u32, 0x20#u32, 0x77#u32, 0x65#u32,
   0x20#u32, 0x63#u32, 0x6f#u32, 0x75#u32, 0x6c#u32, 0x64#u32, 0x20#u32, 0x6e#u32,
   0x6f#u32, 0x74#u32, 0x20#u32, 0x61#u32, 0x6e#u32, 0x73#u32, 0x77#u32, 0x65#u32,
   0x72#u32, 0x20#u32, 0x79#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x6d#u32,
   0x65#u32, 0x73#u32, 0x73#u32, 0x61#u32, 0x67#u32, 0x65#u32, 0x2e#u32]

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

/-! ### PublishDigest: the page it sends, written out -/

/-- The notifier, wrapped: each message is logged whole, and then answered by `inst`. -/
def noticing {H : Type} (inst : Notice H) : Notice (H × List (List Std.U32)) where
  notify := fun st message => do
    let (b, h') ← inst.notify st.1 message
    ok (b, (h', st.2 ++ [message.val]))

/-- White space, as Python's `split` has it. -/
def is_gap (c : Nat) : Bool :=
  (0x09 ≤ c && c ≤ 0x0D) || (0x1C ≤ c && c ≤ 0x20) || c == 0x85 || c == 0xA0 ||
  c == 0x1680 || (0x2000 ≤ c && c ≤ 0x200A) || c == 0x2028 || c == 0x2029 ||
  c == 0x202F || c == 0x205F || c == 0x3000

/-- What ends a line, for any reader: Python's `splitlines` has the longest list. -/
def is_break (c : Nat) : Bool :=
  (0x0A ≤ c && c ≤ 0x0D) || (0x1C ≤ c && c ≤ 0x1E) || c == 0x85 || c == 0x2028 || c == 0x2029

/-- Square brackets become round ones. -/
def round (c : Std.U32) : Std.U32 :=
  if c = 0x5B#u32 then 0x28#u32 else if c = 0x5D#u32 then 0x29#u32 else c

/-- One code point more of a field: white space is held back, and becomes one space if
anything stands before it and after it. -/
def flat_step (s : List Std.U32 × Bool) (c : Std.U32) : List Std.U32 × Bool :=
  if is_gap c.val then (s.1, s.2 || !s.1.isEmpty)
  else (s.1 ++ (if s.2 then [0x20#u32] else []) ++ [c], false)

/-- A field on one line: its words, one space between them. -/
def flat (text : List Std.U32) : List Std.U32 := (text.foldl flat_step ([], false)).1

def category_name : Category → List Std.U32
  | .Release => [0x72#u32, 0x65#u32, 0x6c#u32, 0x65#u32, 0x61#u32, 0x73#u32, 0x65#u32]
  | .Security => [0x73#u32, 0x65#u32, 0x63#u32, 0x75#u32, 0x72#u32, 0x69#u32, 0x74#u32, 0x79#u32]
  | .Research => [0x72#u32, 0x65#u32, 0x73#u32, 0x65#u32, 0x61#u32, 0x72#u32, 0x63#u32, 0x68#u32]
  | .Tooling => [0x74#u32, 0x6f#u32, 0x6f#u32, 0x6c#u32, 0x69#u32, 0x6e#u32, 0x67#u32]
  | .Discussion => [0x64#u32, 0x69#u32, 0x73#u32, 0x63#u32, 0x75#u32, 0x73#u32, 0x73#u32, 0x69#u32, 0x6f#u32, 0x6e#u32]
  | .Other => [0x6f#u32, 0x74#u32, 0x68#u32, 0x65#u32, 0x72#u32]

/-- Prose inside a line: one line, square brackets made round. -/
def plain (text : List Std.U32) : List Std.U32 := (flat text).map round

/-- One code point of an address: a space or a bracket is percent-encoded. -/
def encode (c : Std.U32) : List Std.U32 :=
  if c = 0x20#u32 then [0x25#u32, 0x32#u32, 0x30#u32]
  else if c = 0x28#u32 then [0x25#u32, 0x32#u32, 0x38#u32]
  else if c = 0x29#u32 then [0x25#u32, 0x32#u32, 0x39#u32]
  else if c = 0x5B#u32 then [0x25#u32, 0x35#u32, 0x42#u32]
  else if c = 0x5D#u32 then [0x25#u32, 0x35#u32, 0x44#u32]
  else [c]

/-- "(untitled)", for a title with no words. -/
def title (text : List Std.U32) : List Std.U32 :=
  if flat text = [] then
  [0x28#u32, 0x75#u32, 0x6e#u32, 0x74#u32, 0x69#u32, 0x74#u32, 0x6c#u32,
   0x65#u32, 0x64#u32, 0x29#u32]
  else plain text

/-- `[title](address)`, or the title alone where there is no link. -/
def linked (text link : List Std.U32) : List Std.U32 :=
  if flat link = [] then title text
  else [0x5b#u32] ++ title text ++ [0x5d#u32, 0x28#u32] ++ (flat link).flatMap encode ++
    [0x29#u32]

/-- The entry's title, linked if it has a link: `- [title](address) — summary (category)`. -/
def entry (e : Verdict) : List Std.U32 :=
  [0x2d#u32, 0x20#u32] ++ linked e.title.val e.link.val ++
  [0x20#u32, 0x2014#u32, 0x20#u32] ++ plain e.summary.val ++ [0x20#u32, 0x28#u32] ++
  category_name e.category ++ [0x29#u32, 0xa#u32]

/-- "Overview: " and the overview, or nothing if it has no words. The label keeps what it
says from opening the line. -/
def summing_up (overview : List Std.U32) : List Std.U32 :=
  if flat overview = [] then []
  else
  [0x4f#u32, 0x76#u32, 0x65#u32, 0x72#u32, 0x76#u32, 0x69#u32, 0x65#u32,
   0x77#u32, 0x3a#u32, 0x20#u32] ++
    plain overview

/-- Whether an entry goes under "Must read" (`must`), or under "Worth a look". -/
def listed (must : Bool) (e : Verdict) : Bool :=
  match e.importance with
  | .MustRead => must
  | .WorthALook => !must
  | .Skip => false

/-- "## Must read" or "## Worth a look", a blank line before it and one after. -/
def heading (must : Bool) : List Std.U32 :=
  if must then
  [0xa#u32, 0x23#u32, 0x23#u32, 0x20#u32, 0x4d#u32, 0x75#u32, 0x73#u32, 0x74#u32,
   0x20#u32, 0x72#u32, 0x65#u32, 0x61#u32, 0x64#u32, 0xa#u32, 0xa#u32]
  else
  [0xa#u32, 0x23#u32, 0x23#u32, 0x20#u32, 0x57#u32, 0x6f#u32, 0x72#u32, 0x74#u32,
   0x68#u32, 0x20#u32, 0x61#u32, 0x20#u32, 0x6c#u32, 0x6f#u32, 0x6f#u32, 0x6b#u32,
   0xa#u32, 0xa#u32]

/-- One section: its heading and its entries, or nothing if it has none. -/
def part (must : Bool) (es : List Verdict) : List Std.U32 :=
  if es.filter (listed must) = [] then []
  else heading must ++ (es.filter (listed must)).flatMap entry

/-- The page: "# Feed digest — " and the date, the overview, and the two sections. -/
def page (date overview : List Std.U32) (es : List Verdict) : List Std.U32 :=
  [0x23#u32, 0x20#u32, 0x46#u32, 0x65#u32, 0x65#u32, 0x64#u32, 0x20#u32, 0x64#u32,
   0x69#u32, 0x67#u32, 0x65#u32, 0x73#u32, 0x74#u32, 0x20#u32, 0x2014#u32, 0x20#u32] ++
  plain date ++ [0x0A#u32, 0x0A#u32] ++ summing_up overview ++ [0x0A#u32] ++
  part true es ++ part false es

/-- How many line breaks a text holds. -/
def breaks (text : List Std.U32) : Nat := text.countP (fun c => is_break c.val)

/-- How many a section of `n` entries has: three with its heading, one for each entry. -/
def part_breaks (n : Nat) : Nat := if n = 0 then 0 else 3 + n

end Statements

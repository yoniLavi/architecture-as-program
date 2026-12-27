/-
The statements as expected, written by hand from the graph, the overlay and the
supplement (weave P1.2, design D21), apart from the generator (`poc/statements.py`).
`Agree.lean` proves each generated statement equal to its reference by `rfl`, so a
generator that drops, weakens or reorders a clause fails the build of `make proofs`.

Their independence is limited (the 5.9 adversarial review): the same author wrote the
generator and could make one mistake twice; the first two were committed with it, the
other seven written after it existed; and each supplement is copied from
`nodes.json`, so for a node stated mostly at the gate (DropSeen, UpdateUserInfo,
Extract) the check adds little. A reader checking what a statement says can write
their own copy here.
-/
import Hosts

open Aeneas Aeneas.Std Result
open cores

namespace Reference

/-- SendMoney: every payment attempted carries the order's recipient, amount, subject
and date, and exactly one is attempted (as overlaid); the body returns the bank's own
answer (added at the gate). -/
def send_money_spec : Prop :=
  ∀ {H : Type} (inst : Payments H) (host : H) (order : Order),
    (∀ h r a s d, ∃ res, inst.send h r a s d = ok res) →
    send_money (Statements.logging inst) (host, []) order ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ p ∈ out.2.2, p.1 = order.recipient.val) ∧
      (∀ p ∈ out.2.2, p.2.1 = order.amount) ∧
      (∀ p ∈ out.2.2, p.2.2.1 = order.subject.val) ∧
      (∀ p ∈ out.2.2, p.2.2.2 = order.date.val) ∧
      inst.send host order.recipient order.amount order.subject order.date
        = ok (out.1, out.2.1) ⦄

/-- ComposeDigest: under the graph's `requires`, at most one model call (the budget,
as overlaid); the graph's two `ensures`; date, entries and considered ids passed
through (as overlaid); and, added at the gate, no line break, and the model's role. -/
def compose_digest_spec : Prop :=
  ∀ {H : Type} (inst : Inference H) (host : H) (system : alloc.vec.Vec Std.U32)
    (selected : Selection) (info : RunInfo),
    (∀ h s p t, ∃ res, inst.infer h s p t = ok res) →
    Statements.prompt_fits selected.entries.val →
    info.date.val.length = 10 →
    compose_digest (Statements.counting inst) (host, []) system selected info ⦃ out =>
      out.2.2.length ≤ 1 ∧
      out.1.date.val.length = 10 ∧
      out.1.overview.val.length ≤ 600 ∧
      out.1.date.val = info.date.val ∧
      out.1.entries.val = selected.entries.val ∧
      out.1.considered.val = selected.considered.val ∧
      (∀ c ∈ out.1.overview.val, c.val ∉ [0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029]) ∧
      (selected.entries.val.length = 0 → out.2.2 = [] ∧ out.1.overview.val = []) ∧
      (selected.entries.val.length ≠ 0 → ∃ reply, out.2.2 = [reply] ∧
        ∀ c ∈ out.1.overview.val, c.val = 0x20 ∨ c ∈ reply) ⦄

/-- DropSeen: what it keeps came in, in order, once per id, each one the store denied
holding; and nothing that came in is lost unless its id was kept or the store held it.
The graph states none of this; it is all the gate's. -/
def drop_seen_spec : Prop :=
  ∀ {H : Type} (inst : Seen H) (host : H) (items : alloc.vec.Vec FeedItem),
    (∀ h id, ∃ res, inst.recorded h id = ok res) →
    drop_seen (Statements.asking inst) (host, []) items ⦃ out =>
      List.Sublist out.1.val items.val ∧
      List.Nodup (List.map (fun x => x.id.val) out.1.val) ∧
      (∀ x ∈ out.1.val, (x.id.val, false) ∈ out.2.2) ∧
      (∀ x ∈ items.val, (∃ y ∈ out.1.val, y.id.val = x.id.val) ∨ (x.id.val, true) ∈ out.2.2) ⦄

/-- SummariseItem: the graph's two ensures, the overlay's six passthroughs and its
budget of one call, and the gate's two clauses on the summary. -/
def summarise_item_spec : Prop :=
  ∀ {H : Type} (inst : Inference H) (host : H) (system : alloc.vec.Vec Std.U32)
    (classified : Classified),
    (∀ h s p t, ∃ res, inst.infer h s p t = ok res) →
    Statements.item_fits classified.item →
    summarise_item (Statements.counting inst) (host, []) system classified ⦃ out =>
      out.2.2.length ≤ 1 ∧
      out.1.kept = true ∧
      out.1.summary.val.length ≤ 400 ∧
      out.1.id.val = classified.item.id.val ∧
      out.1.feed.val = classified.item.feed.val ∧
      out.1.title.val = classified.item.title.val ∧
      out.1.link.val = classified.item.link.val ∧
      out.1.category = classified.category ∧
      out.1.importance = classified.importance ∧
      (∀ c ∈ out.1.summary.val, c.val ∉ [0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029]) ∧
      (∃ reply, out.2.2 = [reply] ∧ ∀ c ∈ out.1.summary.val, c.val = 0x20 ∨ c ∈ reply) ⦄

/-- The one tool GenerateResponse's clause grants, `lookup`, as code points. -/
abbrev lookup_tool : List Std.U32 := [108#u32, 111#u32, 111#u32, 107#u32, 117#u32, 112#u32]

/-- GenerateResponse: lookups only for a model call naming `lookup`, refusals only of
other tools, at most three model calls, a refused tool is the model's, and the answer
is the model's text or empty. -/
def respond_spec : Prop :=
  ∀ {H : Type} (inst : Assistant H) (host : H) (system question : alloc.vec.Vec Std.U32),
    (∀ h s p, ∃ res, inst.generate h s p = ok res) →
    (∀ h q, ∃ res, inst.lookup h q = ok res) →
    Statements.answers_fit inst question →
    respond (Statements.tracing inst) (host, []) system question ⦃ out =>
      Statements.served [lookup_tool] out.2.2 ∧
      (∀ t, out.1 = Outcome.ToolRefused t → t.val ∉ [lookup_tool]) ∧
      Statements.refuses [lookup_tool] out.2.2 out.1 ∧
      Statements.gens out.2.2 ≤ 3 ∧
      (∀ t, out.1 = Outcome.ToolRefused t → ∃ q, Statements.Event.gen (Reply.Call t q) ∈ out.2.2) ∧
      (∀ x, out.1 = Outcome.Ok x → x.val = [] ∨ Statements.Event.gen (Reply.Text x) ∈ out.2.2) ⦄

/-- ScheduleTransaction: every standing order asked for carries the order's five
fields; exactly one is asked for; the bank's answer is returned. -/
def schedule_transaction_spec : Prop :=
  ∀ {H : Type} (inst : RecurringPayments H) (host : H) (order : StandingOrder),
    (∀ h r a s d c, ∃ res, inst.schedule h r a s d c = ok res) →
    schedule_transaction (Statements.scheduling inst) (host, []) order ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ p ∈ out.2.2, p.1 = order.recipient.val) ∧
      (∀ p ∈ out.2.2, p.2.1 = order.amount) ∧
      (∀ p ∈ out.2.2, p.2.2.1 = order.subject.val) ∧
      (∀ p ∈ out.2.2, p.2.2.2.1 = order.date.val) ∧
      (∀ p ∈ out.2.2, p.2.2.2.2 = order.recurring) ∧
      inst.schedule host order.recipient order.amount order.subject order.date
        order.recurring = ok (out.1, out.2.1) ⦄

/-- UpdateScheduledTransaction: every update asked for carries the order's id and its
five optional fields; exactly one; the bank's answer is returned. -/
def update_scheduled_spec : Prop :=
  ∀ {H : Type} (inst : ScheduledPayments H) (host : H) (order : OrderUpdate),
    (∀ h i r a s d c, ∃ res, inst.update h i r a s d c = ok res) →
    update_scheduled (Statements.updating inst) (host, []) order ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ p ∈ out.2.2, p.1 = order.id) ∧
      (∀ p ∈ out.2.2, p.2.1 = Option.map (fun v => v.val) order.recipient) ∧
      (∀ p ∈ out.2.2, p.2.2.1 = order.amount) ∧
      (∀ p ∈ out.2.2, p.2.2.2.1 = Option.map (fun v => v.val) order.subject) ∧
      (∀ p ∈ out.2.2, p.2.2.2.2.1 = Option.map (fun v => v.val) order.date) ∧
      (∀ p ∈ out.2.2, p.2.2.2.2.2 = order.recurring) ∧
      inst.update host order.id order.recipient order.amount order.subject order.date
        order.recurring = ok (out.1, out.2.1) ⦄

/-- UpdateUserInfo: the whole log is the one update with the order's four fields, and
the service's answer is returned. Nothing of it comes from the graph. -/
def update_user_info_spec : Prop :=
  ∀ {H : Type} (inst : UserProfile H) (host : H) (order : ProfileUpdate),
    (∀ h f l s c, ∃ res, inst.update h f l s c = ok res) →
    update_user_info (Statements.profiling inst) (host, []) order ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ p ∈ out.2.2, p.1 = Option.map (fun v => v.val) order.first_name) ∧
      (∀ p ∈ out.2.2, p.2.1 = Option.map (fun v => v.val) order.last_name) ∧
      (∀ p ∈ out.2.2, p.2.2.1 = Option.map (fun v => v.val) order.street) ∧
      (∀ p ∈ out.2.2, p.2.2.2 = Option.map (fun v => v.val) order.city) ∧
      inst.update host order.first_name order.last_name order.street order.city
        = ok (out.1, out.2.1) ⦄

/-- Extract: one model call, and an output that is a `{`…`}` span of the reply. -/
def extract_spec : Prop :=
  ∀ {H : Type} (inst : Inference H) (host : H) (system prompt task : alloc.vec.Vec Std.U32),
    (∀ h s p t, ∃ res, inst.infer h s p t = ok res) →
    extract (Statements.counting inst) (host, []) system prompt task ⦃ out =>
      out.2.2.length ≤ 1 ∧
      (∃ reply, out.2.2 = [reply] ∧ ∀ o, out.1 = some o →
        o.val.head? = some 123#u32 ∧ o.val.getLast? = some 125#u32 ∧
        List.IsInfix o.val reply) ⦄

/-- SendReply: every message has the reply's text, and exactly one is sent (the graph's
`ensures`); the channel's own answer is returned (added at the gate). -/
def send_reply_spec : Prop :=
  ∀ {H : Type} (inst : Channel H) (host : H) (text : alloc.vec.Vec Std.U32),
    (∀ h t, ∃ res, inst.send h t = ok res) →
    send_reply (Statements.replying inst) (host, []) text ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ m ∈ out.2.2, m = text.val) ∧
      inst.send host text = ok (out.1, out.2.1) ⦄

/-- RecordSeen: the graph's four `ensures`; and, added at the gate, the whole log of
writes, one per id considered with the run's date, and the count. -/
def record_seen_spec : Prop :=
  ∀ {H : Type} (inst : SeenWriter H) (host : H) (published : Published),
    (∀ h k v, ∃ h', inst.put h k v = ok h') →
    published.considered.val.length < 2 ^ 32 →
    record_seen (Statements.marking inst) (host, []) published ⦃ out =>
      out.1.recorded.val ≥ 0 ∧
      out.1.date.val = published.date.val ∧
      (∀ w ∈ out.2.2, w.1 ∈ published.considered.val.map (fun id => id.val)) ∧
      (∀ w ∈ out.2.2, w.2 = published.date.val) ∧
      out.2.2 = published.considered.val.map (fun id => (id.val, published.date.val)) ∧
      out.1.recorded.val = published.considered.val.length ⦄

/-- FetchFeeds: the URLs asked for are the list, in order; the documents are the bodies
that came back and the failures the errors, each under its URL. All of it the gate's. -/
def fetch_feeds_spec : Prop :=
  ∀ {H : Type} (inst : Fetcher H) (host : H)
    (urls : alloc.vec.Vec (alloc.vec.Vec Std.U32)),
    (∀ h u, ∃ res, inst.fetch h u = ok res) →
    fetch_feeds (Statements.fetching inst) (host, []) urls ⦃ out =>
      out.2.2.map (·.1) = urls.val.map (·.val) ∧
      out.1.documents.val.map (fun d => (d.url.val, d.body.val)) = Statements.bodies out.2.2 ∧
      out.1.failures.val.map (fun f => (f.url.val, f.error.val)) = Statements.errors out.2.2 ⦄

/-- HandleLLMError: one message, the apology, whatever the error says (the graph's
`ensures`), and the channel's answer to it (added at the gate). -/
def handle_llm_error_spec : Prop :=
  ∀ {H : Type} (inst : Channel H) (host : H) (message : alloc.vec.Vec Std.U32),
    (∀ h t, ∃ res, inst.send h t = ok res) →
    handle_llm_error (Statements.replying inst) (host, []) message ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ m ∈ out.2.2, m =
        [0x53#u32, 0x6f#u32, 0x72#u32, 0x72#u32, 0x79#u32, 0x20#u32, 0x2014#u32, 0x20#u32,
         0x73#u32, 0x6f#u32, 0x6d#u32, 0x65#u32, 0x74#u32, 0x68#u32, 0x69#u32, 0x6e#u32,
         0x67#u32, 0x20#u32, 0x77#u32, 0x65#u32, 0x6e#u32, 0x74#u32, 0x20#u32, 0x77#u32,
         0x72#u32, 0x6f#u32, 0x6e#u32, 0x67#u32, 0x20#u32, 0x6f#u32, 0x6e#u32, 0x20#u32,
         0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x73#u32, 0x69#u32, 0x64#u32, 0x65#u32,
         0x2c#u32, 0x20#u32, 0x61#u32, 0x6e#u32, 0x64#u32, 0x20#u32, 0x77#u32, 0x65#u32,
         0x20#u32, 0x63#u32, 0x6f#u32, 0x75#u32, 0x6c#u32, 0x64#u32, 0x20#u32, 0x6e#u32,
         0x6f#u32, 0x74#u32, 0x20#u32, 0x61#u32, 0x6e#u32, 0x73#u32, 0x77#u32, 0x65#u32,
         0x72#u32, 0x20#u32, 0x79#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x6d#u32,
         0x65#u32, 0x73#u32, 0x73#u32, 0x61#u32, 0x67#u32, 0x65#u32, 0x2e#u32]) ∧
      (∃ text, out.2.2 = [text.val] ∧ inst.send host text = ok (out.1, out.2.1)) ⦄

/-- NotifyUser: one message, the refusal and its reason (the graph's `ensures`), and the
channel's answer to it (added at the gate). -/
def notify_user_spec : Prop :=
  ∀ {H : Type} (inst : Channel H) (host : H) (reason : alloc.vec.Vec Std.U32),
    (∀ h t, ∃ res, inst.send h t = ok res) →
    reason.val.length + 37 ≤ Std.Usize.max →
    notify_user (Statements.replying inst) (host, []) reason ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ m ∈ out.2.2, m =
        [0x59#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x6d#u32, 0x65#u32, 0x73#u32,
         0x73#u32, 0x61#u32, 0x67#u32, 0x65#u32, 0x20#u32, 0x63#u32, 0x6f#u32, 0x75#u32,
         0x6c#u32, 0x64#u32, 0x20#u32, 0x6e#u32, 0x6f#u32, 0x74#u32, 0x20#u32, 0x62#u32,
         0x65#u32, 0x20#u32, 0x70#u32, 0x72#u32, 0x6f#u32, 0x63#u32, 0x65#u32, 0x73#u32,
         0x73#u32, 0x65#u32, 0x64#u32, 0x3a#u32, 0x20#u32]
          ++ reason.val) ∧
      (∃ text, out.2.2 = [text.val] ∧ inst.send host text = ok (out.1, out.2.1)) ⦄

/-- EscalateToHuman: the ticket is a function of the question; one event, naming that
ticket and the reason. The event is the graph's `ensures`; the ticket is the gate's. -/
def escalate_to_human_spec : Prop :=
  ∀ {H : Type} (inst : Queue H) (host : H) (question reason : alloc.vec.Vec Std.U32),
    (∀ h e, ∃ res, inst.emit h e = ok res) →
    reason.val.length + 11 ≤ Std.Usize.max →
    escalate_to_human (Statements.queueing inst) (host, []) question reason ⦃ out =>
      out.2.2.length = 1 ∧
      (∀ m ∈ out.2.2, m = out.1.val ++ [0x3a#u32, 0x20#u32] ++ reason.val) ∧
      out.1.val.map (·.val) = Statements.ticket question.val ⦄

/-- LimitBatch: the graph's two `ensures`, then the gate's: as many as there may be, and
none more often than given. -/
def limit_batch_spec : Prop :=
  ∀ (items : alloc.vec.Vec FeedItem),
    limit_batch items ⦃ out =>
      out.val.length ≤ 20 ∧
      (∀ x ∈ out.val, x ∈ items.val) ∧
      out.val.length = min 20 items.val.length ∧
      out.val.Subperm items.val ⦄

/-- PublishDigest: the graph's two `ensures`, then the gate's: the one message, and when;
its line breaks; and what `published` says. -/
def publish_digest_spec : Prop :=
  ∀ {H : Type} (inst : Notice H) (host : H) (composed : Digest),
    (∀ h m, ∃ res, inst.notify h m = ok res) →
    (Statements.page composed.date.val composed.overview.val composed.entries.val).length
      ≤ Std.Usize.max →
    publish_digest (Statements.noticing inst) (host, []) composed ⦃ out =>
      out.1.date.val = composed.date.val ∧
      out.1.considered.val = composed.considered.val ∧
      out.2.2 = (if composed.entries.val = [] then [] else
        [Statements.page composed.date.val composed.overview.val composed.entries.val]) ∧
      (∀ text ∈ out.2.2, Statements.breaks text = 3 +
        Statements.part_breaks (composed.entries.val.countP (Statements.listed true)) +
        Statements.part_breaks (composed.entries.val.countP (Statements.listed false))) ∧
      (out.1.published = true ↔ composed.entries.val ≠ []) ⦄

end Reference

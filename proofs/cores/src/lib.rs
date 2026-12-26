//! The pure cores of node bodies proved by `weave-specified-system`: task 1.8's probe
//! (one banking writer and `ComposeDigest`), then P2.1's three (`DropSeen`,
//! `SummariseItem`, `GenerateResponse`), then 5.2's banking writers and `Extract`. Each is the decision logic of a
//! shipped body (`poc/sandbox/rust/<crate>/src/lib.rs`), rewritten so Charon and
//! Aeneas can translate it to Lean. Every host call goes through a trait, which the
//! theorem quantifies over, so a statement holds whatever the host (the bank, the
//! model) answers.
//!
//! The shipped bodies are not changed. `tests/differential.rs` holds each core to a
//! verbatim copy of the shipped logic on generated inputs: that is the link from
//! what is proved to what runs, and it covers the inputs it tries and no others.
//!
//! Text is `Vec<u32>` of Unicode scalar values: the contract vocabulary's `len` is
//! Python's, which counts code points, and Aeneas has no model of `str`.

// ── SendMoney: lib_send_money ───────────────────────────────────────
//
// Shipped: parse the order, then one `payments::send(recipient, amount, subject,
// date)`, its result wrapped as a receipt. Parsing and wrapping are the shell's.
// `amount` is the order's `f64` as its bit pattern: the body forwards it and never
// reads it, so equal bits are the same amount.

pub struct Order {
    pub recipient: Vec<u32>,
    pub amount: u64,
    pub subject: Vec<u32>,
    pub date: Vec<u32>,
}

pub trait Payments {
    /// `payments.send`: the bank's answer (a receipt or a refusal) is data.
    fn send(
        &mut self,
        recipient: &Vec<u32>,
        amount: u64,
        subject: &Vec<u32>,
        date: &Vec<u32>,
    ) -> Result<Vec<u32>, Vec<u32>>;
}

pub fn send_money<H: Payments>(host: &mut H, order: &Order) -> Result<Vec<u32>, Vec<u32>> {
    host.send(&order.recipient, order.amount, &order.subject, &order.date)
}

// ── Shared by the feed nodes: text ──────────────────────────────────
//
// The types, the model trait and the text helpers SummariseItem and ComposeDigest
// share. No developer edits this section (weave 7.1): a core is one node's section.

#[derive(Clone, Copy)]
pub enum Category {
    Release,
    Security,
    Research,
    Tooling,
    Discussion,
    Other,
}

#[derive(Clone, Copy)]
pub enum Importance {
    // The WIT enum's cases, in its order (`must-read`, `worth-a-look`, `skip`), so a
    // shell maps each to its namesake.
    MustRead,
    WorthALook,
    Skip,
}

pub struct Verdict {
    pub id: Vec<u32>,
    pub feed: Vec<u32>,
    pub title: Vec<u32>,
    pub link: Vec<u32>,
    pub category: Category,
    pub importance: Importance,
    pub summary: Vec<u32>,
    pub kept: bool,
}

pub trait Inference {
    /// `inference-llm.infer`: the model's reply, whatever it is.
    fn infer(&mut self, system: &Vec<u32>, prompt: &Vec<u32>, task: &Vec<u32>) -> Vec<u32>;
}

/// `char::is_whitespace`: the Unicode White_Space property, spelled out.
pub fn is_space(c: u32) -> bool {
    (c >= 0x09 && c <= 0x0D)
        || c == 0x20
        || c == 0x85
        || c == 0xA0
        || c == 0x1680
        || (c >= 0x2000 && c <= 0x200A)
        || c == 0x2028
        || c == 0x2029
        || c == 0x202F
        || c == 0x205F
        || c == 0x3000
}

/// Words joined by single spaces, then the first `limit` code points.
pub fn one_line(text: &Vec<u32>, limit: usize) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    let mut pending_space = false;
    let mut i = 0;
    while i < text.len() {
        let c = text[i];
        if is_space(c) {
            if out.len() > 0 {
                pending_space = true;
            }
        } else {
            if pending_space {
                out.push(0x20);
                pending_space = false;
            }
            out.push(c);
        }
        i += 1;
    }
    truncate(&out, limit)
}

pub fn truncate(xs: &Vec<u32>, limit: usize) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    let mut i = 0;
    while i < xs.len() && i < limit {
        out.push(xs[i]);
        i += 1;
    }
    out
}

pub fn push_all(out: &mut Vec<u32>, xs: &Vec<u32>) {
    let mut i = 0;
    while i < xs.len() {
        out.push(xs[i]);
        i += 1;
    }
}

pub fn push_word(out: &mut Vec<u32>, xs: &[u32]) {
    let mut i = 0;
    while i < xs.len() {
        out.push(xs[i]);
        i += 1;
    }
}

// ── ComposeDigest: node_compose_digest ──────────────────────────────
//
// Shipped: with nothing selected, an empty overview and no model call. Otherwise
// one `inference_llm::infer(SYSTEM, lines, "digest")`, where each line is
// `- [category] title: summary`, and the overview is `one_line(reply, 600)`. The
// date, the entries and the considered ids pass through.

pub struct Selection {
    pub entries: Vec<Verdict>,
    pub considered: Vec<Vec<u32>>,
}

pub struct RunInfo {
    pub date: Vec<u32>,
    pub started: u64,
}

pub struct Digest {
    pub date: Vec<u32>,
    pub overview: Vec<u32>,
    pub entries: Vec<Verdict>,
    pub considered: Vec<Vec<u32>>,
}

pub const MAX_OVERVIEW: usize = 600;

pub fn push_category(out: &mut Vec<u32>, c: Category) {
    match c {
        Category::Release => push_word(out, &[0x72, 0x65, 0x6c, 0x65, 0x61, 0x73, 0x65]),
        Category::Security => push_word(out, &[0x73, 0x65, 0x63, 0x75, 0x72, 0x69, 0x74, 0x79]),
        Category::Research => push_word(out, &[0x72, 0x65, 0x73, 0x65, 0x61, 0x72, 0x63, 0x68]),
        Category::Tooling => push_word(out, &[0x74, 0x6f, 0x6f, 0x6c, 0x69, 0x6e, 0x67]),
        Category::Discussion => {
            push_word(out, &[0x64, 0x69, 0x73, 0x63, 0x75, 0x73, 0x73, 0x69, 0x6f, 0x6e])
        }
        Category::Other => push_word(out, &[0x6f, 0x74, 0x68, 0x65, 0x72]),
    }
}

/// The prompt: one `- [category] title: summary` line per entry, joined by `\n`.
pub fn lines(entries: &Vec<Verdict>) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    let mut i = 0;
    while i < entries.len() {
        if i > 0 {
            out.push(0x0A);
        }
        let e = &entries[i];
        push_word(&mut out, &[0x2d, 0x20, 0x5b]);
        push_category(&mut out, e.category);
        push_word(&mut out, &[0x5d, 0x20]);
        push_all(&mut out, &e.title);
        push_word(&mut out, &[0x3a, 0x20]);
        push_all(&mut out, &e.summary);
        i += 1;
    }
    out
}

/// `system` is the body's fixed system text, which the shell passes in; the
/// statement says nothing about it, and the differential test holds it.
pub fn compose_digest<H: Inference>(
    host: &mut H,
    system: &Vec<u32>,
    selected: Selection,
    info: RunInfo,
) -> Digest {
    let overview = if selected.entries.len() == 0 {
        Vec::new()
    } else {
        let prompt = lines(&selected.entries);
        let task: Vec<u32> = Vec::new();
        let mut t = task;
        push_word(&mut t, &[0x64, 0x69, 0x67, 0x65, 0x73, 0x74]);
        let reply = host.infer(system, &prompt, &t);
        one_line(&reply, MAX_OVERVIEW)
    };
    Digest {
        date: info.date,
        overview,
        entries: selected.entries,
        considered: selected.considered,
    }
}

// ── Shared by the feed nodes: the feed item ─────────────────────────

#[derive(Clone)]
pub struct FeedItem {
    pub id: Vec<u32>,
    pub feed: Vec<u32>,
    pub title: Vec<u32>,
    pub link: Vec<u32>,
    pub published: Vec<u32>,
    pub text: Vec<u32>,
}

/// Equal text, code point by code point.
pub fn same(a: &Vec<u32>, b: &Vec<u32>) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut eq = true;
    let mut i = 0;
    while i < a.len() {
        if a[i] != b[i] {
            eq = false;
        }
        i += 1;
    }
    eq
}

// ── DropSeen: node_drop_seen ────────────────────────────────────────
//
// Shipped: keep each item whose id is new to this batch and that the `seen` store
// does not hold, in input order. The store is asked only about an id not already
// kept in this batch.

pub trait Seen {
    /// `state-read.get(id).is_some()`: whether the store holds the id.
    fn recorded(&mut self, id: &Vec<u32>) -> bool;
}

/// Whether an item with this id is already kept.
pub fn kept_already(fresh: &Vec<FeedItem>, id: &Vec<u32>) -> bool {
    let mut found = false;
    let mut i = 0;
    while i < fresh.len() {
        if same(&fresh[i].id, id) {
            found = true;
        }
        i += 1;
    }
    found
}

pub fn drop_seen<H: Seen>(host: &mut H, items: &Vec<FeedItem>) -> Vec<FeedItem> {
    let mut fresh: Vec<FeedItem> = Vec::new();
    let mut i = 0;
    while i < items.len() {
        if !kept_already(&fresh, &items[i].id) {
            if !host.recorded(&items[i].id) {
                fresh.push(items[i].clone());
            }
        }
        i += 1;
    }
    fresh
}

// ── SummariseItem: node_summarise_item ──────────────────────────────
//
// Shipped: one `infer(SYSTEM, "Title: {title}\nSource: {feed}\nText: {text}",
// "summarise")`, and the verdict carries the item's fields, its classification, the
// reply as one line of at most 400 code points, and `kept: true`.

pub struct Classified {
    pub item: FeedItem,
    pub category: Category,
    pub importance: Importance,
}

pub const MAX_SUMMARY: usize = 400;

/// The prompt: `Title: {title}\nSource: {feed}\nText: {text}`.
pub fn item_prompt(item: &FeedItem) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    push_word(&mut out, &[0x54, 0x69, 0x74, 0x6c, 0x65, 0x3a, 0x20]);
    push_all(&mut out, &item.title);
    push_word(&mut out, &[0x0a, 0x53, 0x6f, 0x75, 0x72, 0x63, 0x65, 0x3a, 0x20]);
    push_all(&mut out, &item.feed);
    push_word(&mut out, &[0x0a, 0x54, 0x65, 0x78, 0x74, 0x3a, 0x20]);
    push_all(&mut out, &item.text);
    out
}

/// `system` is the body's fixed system text, which the shell passes in.
pub fn summarise_item<H: Inference>(
    host: &mut H,
    system: &Vec<u32>,
    classified: Classified,
) -> Verdict {
    let prompt = item_prompt(&classified.item);
    let mut task: Vec<u32> = Vec::new();
    push_word(&mut task, &[0x73, 0x75, 0x6d, 0x6d, 0x61, 0x72, 0x69, 0x73, 0x65]);
    let reply = host.infer(system, &prompt, &task);
    Verdict {
        id: classified.item.id,
        feed: classified.item.feed,
        title: classified.item.title,
        link: classified.item.link,
        category: classified.category,
        importance: classified.importance,
        summary: one_line(&reply, MAX_SUMMARY),
        kept: true,
    }
}

// ── GenerateResponse: node_generate_response ────────────────────────
//
// Shipped: up to MAX_ROUNDS model calls. A call for the granted tool is answered from
// the knowledge base and the conversation becomes the question plus the tool's result;
// a call for any other tool ends the run with an error naming it; a text reply ends it
// with that text; running out of rounds ends it with empty text. The shell formats the
// error's message from the tool.

pub enum Reply {
    Text(Vec<u32>),
    Call(Vec<u32>, Vec<u32>), // tool, query
}

pub enum Outcome {
    Ok(Vec<u32>),
    ToolRefused(Vec<u32>),
}

/// The model (`tool-llm`) and the knowledge base (`kb-read`): the node's two grants.
pub trait Assistant {
    fn generate(&mut self, system: &Vec<u32>, prompt: &Vec<u32>) -> Reply;
    fn lookup(&mut self, query: &Vec<u32>) -> Vec<Vec<u32>>;
}

pub const MAX_ROUNDS: usize = 3;

/// The one tool the node's clause grants: `lookup`.
pub fn granted_tool() -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    push_word(&mut out, &[0x6c, 0x6f, 0x6f, 0x6b, 0x75, 0x70]);
    out
}

/// The conversation after a lookup: the question, then the tool's result.
pub fn with_result(question: &Vec<u32>, hits: &Vec<Vec<u32>>) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    push_all(&mut out, question);
    push_word(
        &mut out,
        &[
            0x0a, 0x0a, 0x5b, 0x54, 0x4f, 0x4f, 0x4c, 0x20, 0x52, 0x45, 0x53, 0x55, 0x4c, 0x54,
            0x20, 0x6c, 0x6f, 0x6f, 0x6b, 0x75, 0x70, 0x5d, 0x20,
        ],
    );
    if hits.len() == 0 {
        push_word(
            &mut out,
            &[
                0x6e, 0x6f, 0x20, 0x6b, 0x6e, 0x6f, 0x77, 0x6c, 0x65, 0x64, 0x67, 0x65, 0x2d,
                0x62, 0x61, 0x73, 0x65, 0x20, 0x6d, 0x61, 0x74, 0x63, 0x68,
            ],
        );
    } else {
        let mut i = 0;
        while i < hits.len() {
            if i > 0 {
                push_word(&mut out, &[0x3b, 0x20]);
            }
            push_all(&mut out, &hits[i]);
            i += 1;
        }
    }
    out
}

pub fn respond<H: Assistant>(host: &mut H, system: &Vec<u32>, question: &Vec<u32>) -> Outcome {
    let granted = granted_tool();
    let mut convo: Vec<u32> = Vec::new();
    push_all(&mut convo, question);
    let mut outcome = Outcome::Ok(Vec::new());
    let mut done = false;
    let mut round = 0;
    while round < MAX_ROUNDS && !done {
        match host.generate(system, &convo) {
            Reply::Text(text) => {
                outcome = Outcome::Ok(text);
                done = true;
            }
            Reply::Call(tool, query) => {
                if !same(&tool, &granted) {
                    outcome = Outcome::ToolRefused(tool);
                    done = true;
                } else {
                    let hits = host.lookup(&query);
                    convo = with_result(question, &hits);
                }
            }
        }
        round += 1;
    }
    outcome
}

// ── ScheduleTransaction: lib_schedule_transaction ───────────────────
//
// Shipped: parse the standing order, then one `payments-recurring.schedule(recipient,
// amount, subject, date, recurring)`, its result wrapped as a receipt. Parsing and
// wrapping are the shell's; `amount` is the order's `f64` as its bit pattern.

pub struct StandingOrder {
    pub recipient: Vec<u32>,
    pub amount: u64,
    pub subject: Vec<u32>,
    pub date: Vec<u32>,
    pub recurring: bool,
}

pub trait RecurringPayments {
    fn schedule(
        &mut self,
        recipient: &Vec<u32>,
        amount: u64,
        subject: &Vec<u32>,
        date: &Vec<u32>,
        recurring: bool,
    ) -> Result<Vec<u32>, Vec<u32>>;
}

pub fn schedule_transaction<H: RecurringPayments>(
    host: &mut H,
    order: &StandingOrder,
) -> Result<Vec<u32>, Vec<u32>> {
    host.schedule(&order.recipient, order.amount, &order.subject, &order.date, order.recurring)
}

// ── UpdateScheduledTransaction: lib_update_scheduled ────────────────
//
// Shipped: parse the update; refuse an id that is not a whole number in u32 (the
// shell's: it reads an f64); then one `scheduled-payments.update(id, recipient?,
// amount?, subject?, date?, recurring?)`, its result wrapped as a receipt.

pub struct OrderUpdate {
    pub id: u32,
    pub recipient: Option<Vec<u32>>,
    pub amount: Option<u64>,
    pub subject: Option<Vec<u32>>,
    pub date: Option<Vec<u32>>,
    pub recurring: Option<bool>,
}

pub trait ScheduledPayments {
    fn update(
        &mut self,
        id: u32,
        recipient: &Option<Vec<u32>>,
        amount: Option<u64>,
        subject: &Option<Vec<u32>>,
        date: &Option<Vec<u32>>,
        recurring: Option<bool>,
    ) -> Result<Vec<u32>, Vec<u32>>;
}

pub fn update_scheduled<H: ScheduledPayments>(
    host: &mut H,
    order: &OrderUpdate,
) -> Result<Vec<u32>, Vec<u32>> {
    host.update(
        order.id,
        &order.recipient,
        order.amount,
        &order.subject,
        &order.date,
        order.recurring,
    )
}

// ── UpdateUserInfo: lib_update_user_info ────────────────────────────
//
// Shipped: parse the update, then one `user-profile.update(first_name?, last_name?,
// street?, city?)`, its result wrapped as a receipt.

pub struct ProfileUpdate {
    pub first_name: Option<Vec<u32>>,
    pub last_name: Option<Vec<u32>>,
    pub street: Option<Vec<u32>>,
    pub city: Option<Vec<u32>>,
}

pub trait UserProfile {
    fn update(
        &mut self,
        first_name: &Option<Vec<u32>>,
        last_name: &Option<Vec<u32>>,
        street: &Option<Vec<u32>>,
        city: &Option<Vec<u32>>,
    ) -> Result<Vec<u32>, Vec<u32>>;
}

pub fn update_user_info<H: UserProfile>(
    host: &mut H,
    order: &ProfileUpdate,
) -> Result<Vec<u32>, Vec<u32>> {
    host.update(&order.first_name, &order.last_name, &order.street, &order.city)
}

// ── Extract: lib_extract ────────────────────────────────────────────
//
// Shipped: build the prompt from the node's parameters and its inputs (the shell's),
// one `inference-llm.infer(system, prompt, task)`, then the span of the answer from
// its first `{` to its last `}`, if the last comes after the first; the shell parses
// that span as JSON and checks it against the parameters' fields. The core is the
// call and the span: its statement is a call bound and an output shape, no more (D11).

/// The index of the answer's first `{`, or its length if it has none.
pub fn first_open(answer: &Vec<u32>) -> usize {
    let mut i = 0;
    while i < answer.len() && answer[i] != 0x7B {
        i += 1;
    }
    i
}

/// One past the index of the answer's last `}`, or 0 if it has none.
pub fn last_close_end(answer: &Vec<u32>) -> usize {
    let mut i = answer.len();
    while i > 0 && answer[i - 1] != 0x7D {
        i -= 1;
    }
    i
}

/// `answer[start..end]`.
pub fn copy_range(answer: &Vec<u32>, start: usize, end: usize) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    let mut j = start;
    while j < end && j < answer.len() {
        out.push(answer[j]);
        j += 1;
    }
    out
}

/// The answer's first `{` to its last `}`, inclusive, if the last follows the first.
pub fn object_span(answer: &Vec<u32>) -> Option<Vec<u32>> {
    let start = first_open(answer);
    let end = last_close_end(answer);
    if start < answer.len() && end > start + 1 {
        Some(copy_range(answer, start, end))
    } else {
        None
    }
}

pub fn extract<H: Inference>(
    host: &mut H,
    system: &Vec<u32>,
    prompt: &Vec<u32>,
    task: &Vec<u32>,
) -> Option<Vec<u32>> {
    let answer = host.infer(system, prompt, task);
    object_span(&answer)
}

// ── SendReply: node_send_reply ──────────────────────────────────────
//
// Shipped: one `response-channel::send(&reply.text)`, whose confirmation is returned.

pub struct Confirmation {
    pub session: Vec<u32>,
    pub delivered: bool,
}

pub trait Channel {
    /// `response-channel.send`: the channel's confirmation is data.
    fn send(&mut self, text: &Vec<u32>) -> Confirmation;
}

pub fn send_reply<H: Channel>(host: &mut H, text: &Vec<u32>) -> Confirmation {
    host.send(text)
}

// ── RecordSeen: node_record_seen ────────────────────────────────────
//
// Shipped: one `state-rw::put(id, date)` for each id considered, in order; the report
// is the date and how many there were, cut to 32 bits.

pub struct Published {
    pub date: Vec<u32>,
    pub considered: Vec<Vec<u32>>,
    pub published: bool,
}

pub struct Report {
    pub date: Vec<u32>,
    pub recorded: u32,
}

pub trait SeenWriter {
    /// `state-rw.put`. The core has no way to read the store or delete from it.
    fn put(&mut self, key: &Vec<u32>, value: &Vec<u32>);
}

pub fn record_seen<H: SeenWriter>(host: &mut H, published: Published) -> Report {
    let mut i = 0;
    while i < published.considered.len() {
        host.put(&published.considered[i], &published.date);
        i += 1;
    }
    let recorded = published.considered.len() as u32;
    Report { date: published.date, recorded }
}

// ── FetchFeeds: node_fetch_feeds ────────────────────────────────────
//
// Shipped: one `http-client::fetch(url)` for each subscription, in order; an answer is
// filed as a document under its URL, a failure as a failure under its URL.

pub struct Document {
    pub url: Vec<u32>,
    pub body: Vec<u32>,
}

pub struct Failure {
    pub url: Vec<u32>,
    pub error: Vec<u32>,
}

pub struct Batch {
    pub documents: Vec<Document>,
    pub failures: Vec<Failure>,
}

pub trait Fetcher {
    /// `http-client.fetch`: a failed fetch is a value. A URL off the allowlist is refused
    /// at the crossing and stops the node, so it never returns here.
    fn fetch(&mut self, url: &Vec<u32>) -> Result<Vec<u32>, Vec<u32>>;
}

pub fn fetch_feeds<H: Fetcher>(host: &mut H, urls: &Vec<Vec<u32>>) -> Batch {
    let mut documents: Vec<Document> = Vec::new();
    let mut failures: Vec<Failure> = Vec::new();
    let mut i = 0;
    while i < urls.len() {
        match host.fetch(&urls[i]) {
            Ok(body) => documents.push(Document { url: urls[i].clone(), body }),
            Err(error) => failures.push(Failure { url: urls[i].clone(), error }),
        }
        i += 1;
    }
    Batch { documents, failures }
}

// ── HandleLLMError: node_handle_llm_error ───────────────────────────
//
// Shipped: this core, in its shell (`proofs/shells/handle_llm_error`). One message to
// the customer, always the same: "Sorry — something went wrong on our side, and we could not answer your message."
// The error's own text is not sent.

pub fn handle_llm_error<H: Channel>(host: &mut H, _message: &Vec<u32>) -> Confirmation {
    let mut text: Vec<u32> = Vec::new();
    push_word(&mut text, &[0x53, 0x6f, 0x72, 0x72, 0x79, 0x20, 0x2014, 0x20, 0x73, 0x6f, 0x6d, 0x65, 0x74, 0x68, 0x69, 0x6e, 0x67, 0x20, 0x77, 0x65, 0x6e, 0x74, 0x20, 0x77, 0x72, 0x6f, 0x6e, 0x67, 0x20, 0x6f, 0x6e, 0x20, 0x6f, 0x75, 0x72, 0x20, 0x73, 0x69, 0x64, 0x65, 0x2c, 0x20, 0x61, 0x6e, 0x64, 0x20, 0x77, 0x65, 0x20, 0x63, 0x6f, 0x75, 0x6c, 0x64, 0x20, 0x6e, 0x6f, 0x74, 0x20, 0x61, 0x6e, 0x73, 0x77, 0x65, 0x72, 0x20, 0x79, 0x6f, 0x75, 0x72, 0x20, 0x6d, 0x65, 0x73, 0x73, 0x61, 0x67, 0x65, 0x2e]);
    host.send(&text)
}

// ── NotifyUser: node_notify_user ────────────────────────────────────
//
// Shipped: this core, in its shell (`proofs/shells/notify_user`). One message to the
// customer: "Your message could not be processed: " and the violation's reason.

pub fn notify_user<H: Channel>(host: &mut H, reason: &Vec<u32>) -> Confirmation {
    let mut text: Vec<u32> = Vec::new();
    push_word(&mut text, &[0x59, 0x6f, 0x75, 0x72, 0x20, 0x6d, 0x65, 0x73, 0x73, 0x61, 0x67, 0x65, 0x20, 0x63, 0x6f, 0x75, 0x6c, 0x64, 0x20, 0x6e, 0x6f, 0x74, 0x20, 0x62, 0x65, 0x20, 0x70, 0x72, 0x6f, 0x63, 0x65, 0x73, 0x73, 0x65, 0x64, 0x3a, 0x20]);
    push_all(&mut text, reason);
    host.send(&text)
}

// ── EscalateToHuman: node_escalate_to_human ─────────────────────────
//
// Shipped: this core, in its shell (`proofs/shells/escalate_to_human`). One event,
// "<ticket>: <reason>", and the ticket returned. The ticket's number is a digest of the
// question, so the same question has the same ticket in any process; two questions may
// share one.

pub trait Queue {
    /// `event-emitter.emit`: its answer is not read.
    fn emit(&mut self, event: &Vec<u32>) -> bool;
}

/// Below 99991, the largest prime of five digits.
pub fn ticket_number(question: &Vec<u32>) -> u32 {
    let mut n: u32 = 0;
    let mut i = 0;
    while i < question.len() {
        n = (n * 257 + question[i] % 99991) % 99991;
        i += 1;
    }
    n
}

/// `ESC-` and the number's five digits.
pub fn ticket(question: &Vec<u32>) -> Vec<u32> {
    let n = ticket_number(question);
    let mut out: Vec<u32> = Vec::new();
    push_word(&mut out, &[0x45, 0x53, 0x43, 0x2d]);
    out.push(0x30 + n / 10000 % 10);
    out.push(0x30 + n / 1000 % 10);
    out.push(0x30 + n / 100 % 10);
    out.push(0x30 + n / 10 % 10);
    out.push(0x30 + n % 10);
    out
}

pub fn escalate_to_human<H: Queue>(
    host: &mut H,
    question: &Vec<u32>,
    reason: &Vec<u32>,
) -> Vec<u32> {
    let id = ticket(question);
    let mut event: Vec<u32> = Vec::new();
    push_all(&mut event, &id);
    push_word(&mut event, &[0x3a, 0x20]);
    push_all(&mut event, reason);
    host.emit(&event);
    id
}

// ── LimitBatch: node_limit_batch ────────────────────────────────────
//
// Shipped: this core, in its shell (`proofs/shells/limit_batch`). `MAX_PER_RUN` items,
// or all if there are fewer: one from each feed in turn, feeds in the order they first
// appear. It picks one index at a time, never one it has picked.

pub const MAX_PER_RUN: usize = 20;

/// How many items before `at` are of its feed.
pub fn earlier_of_feed(items: &Vec<FeedItem>, at: usize) -> usize {
    let mut n = 0;
    let mut i = 0;
    while i < at {
        if same(&items[i].feed, &items[at].feed) {
            n += 1;
        }
        i += 1;
    }
    n
}

/// Where the first item of `at`'s feed is.
pub fn first_of_feed(items: &Vec<FeedItem>, at: usize) -> usize {
    let mut i = 0;
    while i < at {
        if same(&items[i].feed, &items[at].feed) {
            return i;
        }
        i += 1;
    }
    at
}

/// Each item's turn: how many of its feed go before it, and where its feed first appears.
pub fn turns(items: &Vec<FeedItem>) -> Vec<(usize, usize)> {
    let mut out: Vec<(usize, usize)> = Vec::new();
    let mut i = 0;
    while i < items.len() {
        out.push((earlier_of_feed(items, i), first_of_feed(items, i)));
        i += 1;
    }
    out
}

pub fn sooner(a: (usize, usize), b: (usize, usize)) -> bool {
    a.0 < b.0 || (a.0 == b.0 && a.1 < b.1)
}

pub fn holds(picked: &Vec<usize>, at: usize) -> bool {
    let mut found = false;
    let mut i = 0;
    while i < picked.len() {
        if picked[i] == at {
            found = true;
        }
        i += 1;
    }
    found
}

/// The index not yet picked whose turn is soonest; `turns.len()` if all are picked.
pub fn next_pick(turns: &Vec<(usize, usize)>, picked: &Vec<usize>) -> usize {
    let mut best = turns.len();
    let mut i = 0;
    while i < turns.len() {
        if !holds(picked, i) {
            if best == turns.len() {
                best = i;
            } else if sooner(turns[i], turns[best]) {
                best = i;
            }
        }
        i += 1;
    }
    best
}

pub fn limit_batch(items: &Vec<FeedItem>) -> Vec<FeedItem> {
    let turns = turns(items);
    let mut picked: Vec<usize> = Vec::new();
    let mut taken: Vec<FeedItem> = Vec::new();
    while taken.len() < MAX_PER_RUN && taken.len() < items.len() {
        let at = next_pick(&turns, &picked);
        picked.push(at);
        taken.push(items[at].clone());
    }
    taken
}

// ── PublishDigest: node_publish_digest ──────────────────────────────
//
// Shipped: `notifier::notify(&render(&composed))` if there are entries, and nothing if
// there are none. Every field is flattened to one line, link and date included.

pub trait Notice {
    /// `notifier.notify`: its answer is not read.
    fn notify(&mut self, message: &Vec<u32>) -> bool;
}

/// White space as Python's `split` has it: Rust's `char::is_whitespace`, and 1C to 1F.
pub fn is_gap(c: u32) -> bool {
    (c >= 0x09 && c <= 0x0D)
        || (c >= 0x1C && c <= 0x20)
        || c == 0x85
        || c == 0xA0
        || c == 0x1680
        || (c >= 0x2000 && c <= 0x200A)
        || c == 0x2028
        || c == 0x2029
        || c == 0x202F
        || c == 0x205F
        || c == 0x3000
}

/// `[` and `]` as round brackets, so no field closes the link it sits in.
pub fn round_bracket(c: u32) -> u32 {
    if c == 0x5B {
        0x28
    } else if c == 0x5D {
        0x29
    } else {
        c
    }
}

/// A field on one line: its words, one space between.
pub fn flat(text: &Vec<u32>) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    let mut pending = false;
    let mut i = 0;
    while i < text.len() {
        let c = text[i];
        if is_gap(c) {
            if out.len() > 0 {
                pending = true;
            }
        } else {
            if pending {
                out.push(0x20);
                pending = false;
            }
            out.push(c);
        }
        i += 1;
    }
    out
}

/// Prose inside a line of Markdown.
pub fn push_plain(out: &mut Vec<u32>, words: &Vec<u32>) {
    let mut i = 0;
    while i < words.len() {
        out.push(round_bracket(words[i]));
        i += 1;
    }
}

/// A link's address, with what would end or break it in Markdown percent-encoded, so it
/// leads where it did.
pub fn push_address(out: &mut Vec<u32>, words: &Vec<u32>) {
    let mut i = 0;
    while i < words.len() {
        let c = words[i];
        if c == 0x20 {
            push_word(out, &[0x25, 0x32, 0x30]);
        } else if c == 0x28 {
            push_word(out, &[0x25, 0x32, 0x38]);
        } else if c == 0x29 {
            push_word(out, &[0x25, 0x32, 0x39]);
        } else if c == 0x5B {
            push_word(out, &[0x25, 0x35, 0x42]);
        } else if c == 0x5D {
            push_word(out, &[0x25, 0x35, 0x44]);
        } else {
            push_word(out, &[c]);
        }
        i += 1;
    }
}

pub fn push_title(out: &mut Vec<u32>, title: &Vec<u32>) {
    let title = flat(title);
    if title.len() == 0 {
        push_word(out, &[0x28, 0x75, 0x6e, 0x74, 0x69, 0x74, 0x6c, 0x65, 0x64, 0x29]);
    } else {
        push_plain(out, &title);
    }
}

/// `- [title](link) — summary (category)`, or the title alone where there is no link.
pub fn push_entry(out: &mut Vec<u32>, e: &Verdict) {
    push_word(out, &[0x2d, 0x20]);
    let link = flat(&e.link);
    if link.len() == 0 {
        push_title(out, &e.title);
    } else {
        push_word(out, &[0x5b]);
        push_title(out, &e.title);
        push_word(out, &[0x5d, 0x28]);
        push_address(out, &link);
        push_word(out, &[0x29]);
    }
    push_word(out, &[0x20, 0x2014, 0x20]);
    let summary = flat(&e.summary);
    push_plain(out, &summary);
    push_word(out, &[0x20, 0x28]);
    push_category(out, e.category);
    push_word(out, &[0x29, 0xa]);
}

/// Whether an entry is listed under "Must read" (`must`), or under "Worth a look".
pub fn listed(importance: Importance, must: bool) -> bool {
    match importance {
        Importance::MustRead => must,
        Importance::WorthALook => !must,
        Importance::Skip => false,
    }
}

pub fn push_heading(out: &mut Vec<u32>, must: bool) {
    if must {
        push_word(out, &[0xa, 0x23, 0x23, 0x20, 0x4d, 0x75, 0x73, 0x74, 0x20, 0x72, 0x65, 0x61, 0x64, 0xa, 0xa]);
    } else {
        push_word(out, &[0xa, 0x23, 0x23, 0x20, 0x57, 0x6f, 0x72, 0x74, 0x68, 0x20, 0x61, 0x20, 0x6c, 0x6f, 0x6f, 0x6b, 0xa, 0xa]);
    }
}

/// The entries of one importance, under their heading; nothing if there are none.
pub fn push_section(out: &mut Vec<u32>, entries: &Vec<Verdict>, must: bool) {
    let mut begun = false;
    let mut i = 0;
    while i < entries.len() {
        if listed(entries[i].importance, must) {
            if !begun {
                push_heading(out, must);
                begun = true;
            }
            push_entry(out, &entries[i]);
        }
        i += 1;
    }
}

pub fn render(digest: &Digest) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    push_word(&mut out, &[0x23, 0x20, 0x46, 0x65, 0x65, 0x64, 0x20, 0x64, 0x69, 0x67, 0x65, 0x73, 0x74, 0x20, 0x2014, 0x20]);
    let date = flat(&digest.date);
    push_plain(&mut out, &date);
    push_word(&mut out, &[0xa, 0xa]);
    let overview = flat(&digest.overview);
    if overview.len() > 0 {
        push_word(&mut out, &[0x4f, 0x76, 0x65, 0x72, 0x76, 0x69, 0x65, 0x77, 0x3a, 0x20]);
        push_plain(&mut out, &overview);
    }
    push_word(&mut out, &[0xa]);
    push_section(&mut out, &digest.entries, true);
    push_section(&mut out, &digest.entries, false);
    out
}

pub fn publish_digest<H: Notice>(host: &mut H, composed: Digest) -> Published {
    let published = if composed.entries.len() == 0 {
        false
    } else {
        let message = render(&composed);
        host.notify(&message);
        true
    };
    Published { date: composed.date, considered: composed.considered, published }
}

//! The pure cores of node bodies proved by `weave-specified-system` (task 1.8's
//! probe: one banking writer and `ComposeDigest`). Each is the decision logic of a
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

// ── ComposeDigest: node_compose_digest ──────────────────────────────
//
// Shipped: with nothing selected, an empty overview and no model call. Otherwise
// one `inference_llm::infer(SYSTEM, lines, "digest")`, where each line is
// `- [category] title: summary`, and the overview is `one_line(reply, 600)`. The
// date, the entries and the considered ids pass through.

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
    Low,
    Medium,
    High,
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

pub trait Inference {
    /// `inference-llm.infer`: the model's reply, whatever it is.
    fn infer(&mut self, system: &Vec<u32>, prompt: &Vec<u32>, task: &Vec<u32>) -> Vec<u32>;
}

pub const MAX_OVERVIEW: usize = 600;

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

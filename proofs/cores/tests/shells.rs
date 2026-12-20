//! The four banking writers' shells against their cores (weave 5.9, after the
//! adversarial review: `differential.rs` compared each writer only after parsing, so a
//! shell that swapped two fields would have passed).
//!
//! Each `run` between `// SHIPPED <path>` and `// END SHIPPED` is the shipped body's
//! `run`, line for line (`tests/test_differential_copies.py` holds it to the file). The
//! host interface it calls is replaced by a module of the same name that records the
//! call, and `order`, `text`, `opt_text` and `receipt` are the shipped crate's own
//! (`lib_common`, a test dependency). Each test generates field values, encodes them as
//! the JSON input the runtime gives the component, runs the shipped shell, and runs the
//! core on the same values given directly: the host calls and the results must agree.
//! What this reaches: the parse and the field-to-argument mapping, on generated values.
//! What it does not: the WIT lifting (`wit-bindgen`), the runtime's JSON encoding.

use cores::*;
use lib_common::{json, Map, Value};
use std::cell::RefCell;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn below(&mut self, n: u64) -> u64 {
        self.next() % n
    }
    fn text(&mut self, max: u64) -> String {
        const CHARS: &[char] =
            &['a', 'Z', '7', '"', '\\', '/', ' ', '\n', '\u{e9}', '\u{1f600}', '\u{2028}', '\0'];
        (0..self.below(max)).map(|_| CHARS[self.below(CHARS.len() as u64) as usize]).collect()
    }
    /// A finite f64 (JSON has no other), from every part of the range.
    fn amount(&mut self) -> f64 {
        loop {
            let a = match self.below(3) {
                0 => f64::from_bits(self.next()),
                1 => (self.below(1_000_000) as f64) / 100.0,
                _ => self.below(10_000) as f64,
            };
            if a.is_finite() {
                return a;
            }
        }
    }
}

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn string(v: &[u32]) -> String {
    v.iter().map(|c| char::from_u32(*c).unwrap()).collect()
}

fn input(record: Map<String, Value>) -> Vec<String> {
    vec![Value::Object(record).to_string()]
}

/// A field present with a value, present as `null`, or absent: the runtime gives all
/// three for an optional field.
fn put<T: Into<Value>>(r: &mut Rng, m: &mut Map<String, Value>, k: &str, v: Option<T>) {
    match v {
        Some(v) => {
            m.insert(k.into(), v.into());
        }
        None => {
            if r.below(2) == 0 {
                m.insert(k.into(), Value::Null);
            }
        }
    }
}

fn maybe_text(r: &mut Rng) -> Option<String> {
    if r.below(2) == 0 { None } else { Some(r.text(10)) }
}

// ── SendMoney ───────────────────────────────────────────────────────

mod send_money_shell {
    use lib_common::{order, receipt, text};
    use std::cell::RefCell;
    thread_local!(pub static CALLS: RefCell<Vec<(String, f64, String, String)>> = RefCell::new(Vec::new()));
    pub mod payments {
        pub fn send(r: &str, a: f64, s: &str, d: &str) -> Result<String, String> {
            super::CALLS.with(|c| c.borrow_mut().push((r.into(), a, s.into(), d.into())));
            if a.to_bits() % 2 == 0 { Ok("{\"id\": 1}".into()) } else { Err("refused".into()) }
        }
    }
    // SHIPPED poc/sandbox/rust/lib_send_money/src/lib.rs
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "PaymentOrder")?;
        let amount = o.get("amount").and_then(|v| v.as_f64()).unwrap_or_default();
        receipt(payments::send(
            &text(&o, "recipient"),
            amount,
            &text(&o, "subject"),
            &text(&o, "date"),
        ))
    }
    // END SHIPPED
    pub fn shell(inputs: Vec<String>) -> Result<String, String> {
        run(String::new(), inputs)
    }
}

struct Bank(Vec<(Vec<u32>, u64, Vec<u32>, Vec<u32>)>);
impl Payments for Bank {
    fn send(&mut self, r: &Vec<u32>, a: u64, s: &Vec<u32>, d: &Vec<u32>) -> Result<Vec<u32>, Vec<u32>> {
        self.0.push((r.clone(), a, s.clone(), d.clone()));
        if a % 2 == 0 { Ok(units("{\"id\": 1}")) } else { Err(units("refused")) }
    }
}

fn wrapped(core: Result<Vec<u32>, Vec<u32>>) -> Result<String, String> {
    lib_common::receipt(core.map(|v| string(&v)).map_err(|v| string(&v)))
}

#[test]
fn send_money_shell_agrees() {
    let mut r = Rng(0x5eed_1101);
    for _ in 0..5_000 {
        let (recipient, subject, date, amount) = (r.text(12), r.text(12), r.text(12), r.amount());
        let mut m = Map::new();
        m.insert("recipient".into(), json!(recipient));
        m.insert("amount".into(), json!(amount));
        m.insert("subject".into(), json!(subject));
        m.insert("date".into(), json!(date));
        send_money_shell::CALLS.with(|c| c.borrow_mut().clear());
        let shipped = send_money_shell::shell(input(m));
        let calls: Vec<_> = send_money_shell::CALLS.with(|c| c.borrow().clone());
        let mut bank = Bank(Vec::new());
        let order = Order { recipient: units(&recipient), amount: amount.to_bits(),
                            subject: units(&subject), date: units(&date) };  // fmt: skip
        let core = send_money(&mut bank, &order);
        let shipped_calls: Vec<_> =
            calls.iter().map(|(r, a, s, d)| (units(r), a.to_bits(), units(s), units(d))).collect();
        assert_eq!(bank.0, shipped_calls, "amount {amount:e}");
        assert_eq!(wrapped(core), shipped);
    }
}

// ── ScheduleTransaction ─────────────────────────────────────────────

mod schedule_shell {
    use lib_common::{order, receipt, text};
    use std::cell::RefCell;
    type Call = (String, f64, String, String, bool);
    thread_local!(pub static CALLS: RefCell<Vec<Call>> = RefCell::new(Vec::new()));
    pub mod payments_recurring {
        pub fn schedule(r: &str, a: f64, s: &str, d: &str, rec: bool) -> Result<String, String> {
            super::CALLS.with(|c| c.borrow_mut().push((r.into(), a, s.into(), d.into(), rec)));
            if a.to_bits() % 3 == 0 { Err("refused".into()) } else { Ok("ok".into()) }
        }
    }
    // SHIPPED poc/sandbox/rust/lib_schedule_transaction/src/lib.rs
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "StandingOrder")?;
        let amount = o.get("amount").and_then(|v| v.as_f64()).unwrap_or_default();
        let recurring = o
            .get("recurring")
            .and_then(|v| v.as_bool())
            .unwrap_or_default();
        receipt(payments_recurring::schedule(
            &text(&o, "recipient"),
            amount,
            &text(&o, "subject"),
            &text(&o, "date"),
            recurring,
        ))
    }
    // END SHIPPED
    pub fn shell(inputs: Vec<String>) -> Result<String, String> {
        run(String::new(), inputs)
    }
}

struct Standing(Vec<(Vec<u32>, u64, Vec<u32>, Vec<u32>, bool)>);
impl RecurringPayments for Standing {
    fn schedule(&mut self, r: &Vec<u32>, a: u64, s: &Vec<u32>, d: &Vec<u32>, rec: bool)
        -> Result<Vec<u32>, Vec<u32>> {  // fmt: skip
        self.0.push((r.clone(), a, s.clone(), d.clone(), rec));
        if a % 3 == 0 { Err(units("refused")) } else { Ok(units("ok")) }
    }
}

#[test]
fn schedule_transaction_shell_agrees() {
    let mut r = Rng(0x5eed_1606);
    for _ in 0..5_000 {
        let (recipient, subject, date, amount) = (r.text(12), r.text(12), r.text(12), r.amount());
        let recurring = r.below(2) == 0;
        let mut m = Map::new();
        m.insert("recipient".into(), json!(recipient));
        m.insert("amount".into(), json!(amount));
        m.insert("subject".into(), json!(subject));
        m.insert("date".into(), json!(date));
        m.insert("recurring".into(), json!(recurring));
        schedule_shell::CALLS.with(|c| c.borrow_mut().clear());
        let shipped = schedule_shell::shell(input(m));
        let calls: Vec<_> = schedule_shell::CALLS.with(|c| c.borrow().clone());
        let mut bank = Standing(Vec::new());
        let order = StandingOrder { recipient: units(&recipient), amount: amount.to_bits(),
            subject: units(&subject), date: units(&date), recurring };  // fmt: skip
        let core = schedule_transaction(&mut bank, &order);
        let shipped_calls: Vec<_> = calls
            .iter()
            .map(|(r, a, s, d, rec)| (units(r), a.to_bits(), units(s), units(d), *rec))
            .collect();
        assert_eq!(bank.0, shipped_calls);
        assert_eq!(wrapped(core), shipped);
    }
}

// ── UpdateScheduledTransaction ──────────────────────────────────────

mod update_scheduled_shell {
    use lib_common::{opt_text, order, receipt};
    use std::cell::RefCell;
    type Call = (u32, Option<String>, Option<f64>, Option<String>, Option<String>, Option<bool>);
    thread_local!(pub static CALLS: RefCell<Vec<Call>> = RefCell::new(Vec::new()));
    pub mod scheduled_payments {
        pub fn update(id: u32, r: Option<&str>, a: Option<f64>, s: Option<&str>, d: Option<&str>,
                      rec: Option<bool>) -> Result<String, String> {  // fmt: skip
            super::CALLS.with(|c| {
                c.borrow_mut()
                    .push((id, r.map(Into::into), a, s.map(Into::into), d.map(Into::into), rec))
            });
            if id % 2 == 0 { Ok("ok".into()) } else { Err("no such order".into()) }
        }
    }
    // SHIPPED poc/sandbox/rust/lib_update_scheduled/src/lib.rs
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "OrderUpdate")?;
        let id = o.get("id").and_then(|v| v.as_f64()).unwrap_or(-1.0);
        if id < 0.0 || id.fract() != 0.0 || id > u32::MAX as f64 {
            return Err(format!("order id {id} is not a non-negative integer"));
        }
        receipt(scheduled_payments::update(
            id as u32,
            opt_text(&o, "recipient").as_deref(),
            o.get("amount").and_then(|v| v.as_f64()),
            opt_text(&o, "subject").as_deref(),
            opt_text(&o, "date").as_deref(),
            o.get("recurring").and_then(|v| v.as_bool()),
        ))
    }
    // END SHIPPED
    pub fn shell(inputs: Vec<String>) -> Result<String, String> {
        run(String::new(), inputs)
    }
}

type Update = (u32, Option<Vec<u32>>, Option<u64>, Option<Vec<u32>>, Option<Vec<u32>>, Option<bool>);
struct Orders(Vec<Update>);
impl ScheduledPayments for Orders {
    fn update(&mut self, id: u32, r: &Option<Vec<u32>>, a: Option<u64>, s: &Option<Vec<u32>>,
              d: &Option<Vec<u32>>, rec: Option<bool>) -> Result<Vec<u32>, Vec<u32>> {  // fmt: skip
        self.0.push((id, r.clone(), a, s.clone(), d.clone(), rec));
        if id % 2 == 0 { Ok(units("ok")) } else { Err(units("no such order")) }
    }
}

#[test]
fn update_scheduled_shell_agrees() {
    let mut r = Rng(0x5eed_1707);
    let mut refused = 0;
    for _ in 0..5_000 {
        // A whole number in u32, or one the shell must refuse before any call.
        let (id_json, id): (Value, Option<u32>) = match r.below(6) {
            0 => (json!(-1 - r.below(1000) as i64), None),
            1 => (json!(r.below(1000) as f64 + 0.5), None),
            2 => (json!(u32::MAX as u64 + 1 + r.below(1000)), None),
            _ => {
                let id = r.next() as u32;
                (json!(id), Some(id))
            }
        };
        let (recipient, subject, date) = (maybe_text(&mut r), maybe_text(&mut r), maybe_text(&mut r));
        let amount = if r.below(2) == 0 { None } else { Some(r.amount()) };
        let recurring = [None, Some(true), Some(false)][r.below(3) as usize];
        let mut m = Map::new();
        m.insert("id".into(), id_json);
        put(&mut r, &mut m, "recipient", recipient.clone());
        put(&mut r, &mut m, "amount", amount);
        put(&mut r, &mut m, "subject", subject.clone());
        put(&mut r, &mut m, "date", date.clone());
        put(&mut r, &mut m, "recurring", recurring);
        update_scheduled_shell::CALLS.with(|c| c.borrow_mut().clear());
        let shipped = update_scheduled_shell::shell(input(m));
        let calls: Vec<_> = update_scheduled_shell::CALLS.with(|c| c.borrow().clone());
        let Some(id) = id else {
            assert!(calls.is_empty() && shipped.is_err(), "an id outside u32 reached the bank");
            refused += 1;
            continue;
        };
        let mut orders = Orders(Vec::new());
        let order = OrderUpdate { id, recipient: recipient.as_deref().map(units),
            amount: amount.map(f64::to_bits), subject: subject.as_deref().map(units),
            date: date.as_deref().map(units), recurring };  // fmt: skip
        let core = update_scheduled(&mut orders, &order);
        let shipped_calls: Vec<Update> = calls
            .iter()
            .map(|(i, r, a, s, d, rec)| {
                (*i, r.as_deref().map(units), a.map(f64::to_bits), s.as_deref().map(units),
                 d.as_deref().map(units), *rec)  // fmt: skip
            })
            .collect();
        assert_eq!(orders.0, shipped_calls);
        assert_eq!(wrapped(core), shipped);
    }
    assert!(refused > 1_000, "the refusal path was reached {refused} times");
}

// ── UpdateUserInfo ──────────────────────────────────────────────────

mod update_user_info_shell {
    use lib_common::{opt_text, order, receipt};
    use std::cell::RefCell;
    type Call = (Option<String>, Option<String>, Option<String>, Option<String>);
    thread_local!(pub static CALLS: RefCell<Vec<Call>> = RefCell::new(Vec::new()));
    pub mod user_profile {
        pub fn update(f: Option<&str>, l: Option<&str>, s: Option<&str>, c: Option<&str>)
            -> Result<String, String> {  // fmt: skip
            super::CALLS.with(|k| {
                k.borrow_mut().push((f.map(Into::into), l.map(Into::into), s.map(Into::into),
                                     c.map(Into::into)))  // fmt: skip
            });
            if f.is_some() { Ok("ok".into()) } else { Err("refused".into()) }
        }
    }
    // SHIPPED poc/sandbox/rust/lib_update_user_info/src/lib.rs
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "ProfileUpdate")?;
        receipt(user_profile::update(
            opt_text(&o, "first_name").as_deref(),
            opt_text(&o, "last_name").as_deref(),
            opt_text(&o, "street").as_deref(),
            opt_text(&o, "city").as_deref(),
        ))
    }
    // END SHIPPED
    pub fn shell(inputs: Vec<String>) -> Result<String, String> {
        run(String::new(), inputs)
    }
}

type ProfileCall = (Option<Vec<u32>>, Option<Vec<u32>>, Option<Vec<u32>>, Option<Vec<u32>>);
struct Profiles(Vec<ProfileCall>);
impl UserProfile for Profiles {
    fn update(&mut self, f: &Option<Vec<u32>>, l: &Option<Vec<u32>>, s: &Option<Vec<u32>>,
              c: &Option<Vec<u32>>) -> Result<Vec<u32>, Vec<u32>> {  // fmt: skip
        self.0.push((f.clone(), l.clone(), s.clone(), c.clone()));
        if f.is_some() { Ok(units("ok")) } else { Err(units("refused")) }
    }
}

#[test]
fn update_user_info_shell_agrees() {
    let mut r = Rng(0x5eed_1808);
    for _ in 0..5_000 {
        let (f, l, s, c) = (maybe_text(&mut r), maybe_text(&mut r), maybe_text(&mut r), maybe_text(&mut r));
        let mut m = Map::new();
        put(&mut r, &mut m, "first_name", f.clone());
        put(&mut r, &mut m, "last_name", l.clone());
        put(&mut r, &mut m, "street", s.clone());
        put(&mut r, &mut m, "city", c.clone());
        update_user_info_shell::CALLS.with(|k| k.borrow_mut().clear());
        let shipped = update_user_info_shell::shell(input(m));
        let calls: Vec<_> = update_user_info_shell::CALLS.with(|k| k.borrow().clone());
        let mut profiles = Profiles(Vec::new());
        let order = ProfileUpdate { first_name: f.as_deref().map(units), last_name: l.as_deref().map(units),
            street: s.as_deref().map(units), city: c.as_deref().map(units) };  // fmt: skip
        let core = update_user_info(&mut profiles, &order);
        let shipped_calls: Vec<ProfileCall> = calls
            .iter()
            .map(|(f, l, s, c)| (f.as_deref().map(units), l.as_deref().map(units),
                                 s.as_deref().map(units), c.as_deref().map(units)))  // fmt: skip
            .collect();
        assert_eq!(profiles.0, shipped_calls);
        assert_eq!(wrapped(core), shipped);
    }
}

#[allow(dead_code)]
fn _unused(_: RefCell<()>) {}

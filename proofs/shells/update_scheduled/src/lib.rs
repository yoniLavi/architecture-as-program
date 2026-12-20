//! The shell of `UpdateScheduledTransaction` (weave 7.1): the world
//! `lib-update-scheduled`, run by the proved core `cores::update_scheduled`. Parsing,
//! the id check (the shipped body's: it reads an f64) and the receipt are the shipped
//! body's own. The update made is the core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "lib-update-scheduled" });

use crate::aap::caps::scheduled_payments;
use lib_common::{opt_text, order, receipt};

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text_of(v: &[u32]) -> String {
    // Every code point the core passes on came from a string it was given.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
}

fn opt_units(s: Option<String>) -> Option<Vec<u32>> {
    s.map(|s| units(&s))
}

fn opt_str(v: &Option<Vec<u32>>) -> Option<String> {
    v.as_ref().map(|v| text_of(v))
}

/// The host's answer, back as the core's value.
fn answer(r: Result<String, String>) -> Result<Vec<u32>, Vec<u32>> {
    r.map(|s| units(&s)).map_err(|s| units(&s))
}

/// The core's answer, as the shipped body returns it.
fn wrapped(r: Result<Vec<u32>, Vec<u32>>) -> Result<String, String> {
    receipt(r.map(|v| text_of(&v)).map_err(|v| text_of(&v)))
}

struct Bank;

impl cores::ScheduledPayments for Bank {
    fn update(
        &mut self,
        id: u32,
        recipient: &Option<Vec<u32>>,
        amount: Option<u64>,
        subject: &Option<Vec<u32>>,
        date: &Option<Vec<u32>>,
        recurring: Option<bool>,
    ) -> Result<Vec<u32>, Vec<u32>> {
        answer(scheduled_payments::update(
            id,
            opt_str(recipient).as_deref(),
            amount.map(f64::from_bits),
            opt_str(subject).as_deref(),
            opt_str(date).as_deref(),
            recurring,
        ))
    }
}

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "OrderUpdate")?;
        let id = o.get("id").and_then(|v| v.as_f64()).unwrap_or(-1.0);
        if id < 0.0 || id.fract() != 0.0 || id > u32::MAX as f64 {
            return Err(format!("order id {id} is not a non-negative integer"));
        }
        let core_order = cores::OrderUpdate {
            id: id as u32,
            recipient: opt_units(opt_text(&o, "recipient")),
            amount: o.get("amount").and_then(|v| v.as_f64()).map(f64::to_bits),
            subject: opt_units(opt_text(&o, "subject")),
            date: opt_units(opt_text(&o, "date")),
            recurring: o.get("recurring").and_then(|v| v.as_bool()),
        };
        wrapped(cores::update_scheduled(&mut Bank, &core_order))
    }
}

export!(Node);
